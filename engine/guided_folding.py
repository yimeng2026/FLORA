# engine/guided_folding.py
# bio-fold 背后的可微引导核心去噪循环：
#   把大模型传来的 GuidancePotentialSpec 编译成每一步去噪都生效的可微梯度场，
#   并结合 SMC 粒子重采样 与 OpenMM 物理弛豫（弛豫见 service.py 的 /relax）。
#
# 破局机制（四层递进逼近隐空间耦合）：
#   1) 推理期能量引导流匹配  v~(x_t,t) = v_theta - lambda(t) * grad_{x_t} E_LLM(x1_hat)
#   2) 去噪中途分支与重采样  Feynman-Kac / SMC Steering（K 条粒子轨迹）
#   3) 局部掩码重绘 + 物理力场弛豫
#   4) 全链路谱系记忆（graphrag + method-lineage）
import torch
import torch.nn.functional as F
from typing import List, Dict, Any, Optional, Tuple


def flat_bottom_potential(val: torch.Tensor, vmin: float, vmax: float, k: float = 2.0) -> torch.Tensor:
    """平底势能：在 [vmin, vmax] 区间内梯度为 0，不干扰折叠头原生精度；超出则施加二次惩罚。"""
    below = F.relu(vmin - val)
    above = F.relu(val - vmax)
    return k * (below.pow(2) + above.pow(2))


def compile_llm_energy_fn(guidance_spec: Dict[str, Any], residue_index_map: Dict[tuple, int]):
    """将大模型输出的 GuidancePotentialSpec 编译为可微 PyTorch 能量函数 E(x1_hat)。"""
    terms = guidance_spec.get("terms", [])

    def energy_fn(coords_pred: torch.Tensor) -> torch.Tensor:
        # coords_pred: [K, N_atoms, 3]
        total_energy = torch.zeros(coords_pred.shape[0], device=coords_pred.device)
        for term in terms:
            w = float(term["weight"])
            ttype = term["type"]
            p = term["params"]

            if ttype == "distance_bound" and len(term["selectors"]) == 2:
                idx1 = residue_index_map[(term["selectors"][0]["chain"], term["selectors"][0]["resIndex"],
                                          term["selectors"][0].get("atomName", "CA"))]
                idx2 = residue_index_map[(term["selectors"][1]["chain"], term["selectors"][1]["resIndex"],
                                          term["selectors"][1].get("atomName", "CA"))]
                dist = torch.norm(coords_pred[:, idx1, :] - coords_pred[:, idx2, :], dim=-1)
                total_energy = total_energy + w * flat_bottom_potential(
                    dist, p.get("min", 0.0), p.get("max", 999.0), p.get("kFlatBottom", 2.0)
                )

            elif ttype == "rg_compaction":
                indices = [
                    residue_index_map[(s["chain"], s["resIndex"], s.get("atomName", "CA"))]
                    for s in term["selectors"]
                ]
                sub = coords_pred[:, indices, :]
                center = sub.mean(dim=1, keepdim=True)
                rg = torch.sqrt(((sub - center) ** 2).sum(dim=-1).mean(dim=-1) + 1e-8)
                total_energy = total_energy + w * flat_bottom_potential(
                    rg, p.get("min", 0.0), p.get("max", 999.0), p.get("kFlatBottom", 1.0)
                )
            # angle_bound / pocket_enclosure / interface_contact 同构扩展
        return total_energy

    return energy_fn


def guidance_schedule(t: float, mode: str, base_scale: float) -> float:
    """时间步引导权重调度：前期定全局拓扑，后期避免破坏局部原子键长。"""
    if mode == "cosine_warmup":
        return base_scale * float(torch.sin(torch.tensor(t * 3.1415926)))
    elif mode == "late_stage":
        return base_scale * (t ** 2)
    return base_scale


def guided_flow_matching_sample(
    structure_head,
    seq_embeddings: torch.Tensor,       # 来自 ESM2-3B / SaProt 等编码器
    guidance_spec: Dict[str, Any],
    residue_index_map: Dict[tuple, int],
    num_steps: int = 50,
    fixed_mask: Optional[torch.Tensor] = None,   # [N_atoms, 1]，用于局部重绘
    init_coords: Optional[torch.Tensor] = None,  # 局部重绘时的参考坐标
) -> Tuple[torch.Tensor, list]:
    K = guidance_spec.get("smcParticles", 4)
    checkpoints = set(round(c, 2) for c in guidance_spec.get("smcCheckpoints", [0.35, 0.7]))
    energy_fn = compile_llm_energy_fn(guidance_spec, residue_index_map)

    N_atoms = len(residue_index_map)
    x_t = torch.randn((K, N_atoms, 3), device=seq_embeddings.device)
    if init_coords is not None and fixed_mask is not None:
        # 局部重绘初始化：固定区保留参考坐标，重绘区注入噪声
        x_t = fixed_mask * init_coords + (1 - fixed_mask) * x_t

    dt = 1.0 / num_steps
    telemetry = []

    for step in range(num_steps):
        t = step * dt
        lam = guidance_schedule(t, guidance_spec.get("schedule", "cosine_warmup"),
                                guidance_spec.get("guidanceScale", 0.5))

        with torch.enable_grad():
            x_in = x_t.detach().requires_grad_(True)
            # 1. 结构头前向预测速度场 v_theta(x_t, t)
            v_theta = structure_head(x_in, t, seq_embeddings.expand(K, -1, -1))
            # 2. 流匹配一步线性外推干净坐标估计 x1_hat = x_t + (1 - t) * v_theta
            x1_hat = x_in + (1.0 - t) * v_theta
            # 3. 计算大模型编译势能并求导
            E = energy_fn(x1_hat)
            grad_x = torch.autograd.grad(E.sum(), x_in)[0]

        # 梯度裁剪防止数值爆炸破坏蛋白质主链几何（防爆炸，不防方向错误 → 见 fightingDiagnostic）
        grad_norm = torch.norm(grad_x, dim=-1, keepdim=True).clamp(min=1e-6)
        grad_x = grad_x * torch.clamp(1.0 / grad_norm, max=1.0)

        v_guided = v_theta - lam * grad_x
        x_next = (x_t + dt * v_guided).detach()

        # 若为局部重绘，强制锚定高置信度核心区
        if init_coords is not None and fixed_mask is not None:
            x_next = fixed_mask * init_coords + (1 - fixed_mask) * x_next
        x_t = x_next

        # 4. 中途 Checkpoint 粒子重采样 (SMC Steering)
        t_round = round((step + 1) * dt, 2)
        if t_round in checkpoints and K > 1:
            with torch.no_grad():
                weights = torch.softmax(-E / max(0.1, 1.0 - t), dim=0)
                indices = torch.multinomial(weights, num_samples=K, replacement=True)
                x_t = x_t[indices]
                telemetry.append({"t": t_round, "minEnergy": float(E.min()), "meanEnergy": float(E.mean())})

    # 最终选出势能最低且几何最优的粒子
    with torch.no_grad():
        final_E = energy_fn(x_t)
        best_idx = int(torch.argmin(final_E))
    return x_t[best_idx], telemetry
