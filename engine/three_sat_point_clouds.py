"""
3-SAT Topological Point Cloud Generator
Generates point clouds of 3-SAT solution/energy landscapes across the critical
clause-to-variable phase transition (alpha = m / n ≈ 4.26) for Topological Data
Analysis (Vietoris-Rips filtrations & Betti number computation).

Compatible with Sentinari Vision Lab & TDA pipelines (NumPy / SciPy / Ripser / Gudhi).
"""

import argparse
import json
import numpy as np


def generate_random_3sat(num_vars: int, alpha: float, seed: int = 42) -> np.ndarray:
    """
    Generates a random 3-SAT instance with `num_vars` variables and
    m = int(round(alpha * num_vars)) clauses.
    Each clause has 3 distinct variables with random signs (+1 or -1).
    """
    rng = np.random.default_rng(seed)
    num_clauses = max(1, int(round(alpha * num_vars)))
    clauses = np.zeros((num_clauses, 3), dtype=np.int32)

    for i in range(num_clauses):
        vars_chosen = rng.choice(np.arange(1, num_vars + 1), size=3, replace=False)
        signs = rng.choice([-1, 1], size=3)
        clauses[i] = vars_chosen * signs

    return clauses


def evaluate_energy(assignments: np.ndarray, clauses: np.ndarray) -> np.ndarray:
    """
    Computes the energy (number of unsatisfied clauses) for a batch of binary
    assignments of shape (N, num_vars) with values in {-1, +1}.
    """
    var_indices = np.abs(clauses) - 1          # Shape: (m, 3)
    req_signs = np.sign(clauses)               # Shape: (m, 3)

    # Gather assigned values for each literal in each clause: (N, m, 3)
    assigned_literals = assignments[:, var_indices]
    satisfied_literals = (assigned_literals == req_signs[None, :, :])
    satisfied_clauses = np.any(satisfied_literals, axis=2)  # Shape: (N, m)

    # Energy = count of unsatisfied clauses
    unsatisfied_counts = np.sum(~satisfied_clauses, axis=1)
    return unsatisfied_counts


def sample_landscape_point_cloud(
    num_vars: int,
    clauses: np.ndarray,
    num_samples: int = 2000,
    energy_threshold: int | None = None,
    include_energy_coord: bool = True,
    seed: int = 42,
) -> tuple[np.ndarray, np.ndarray]:
    """
    Samples variable assignments and filters low-energy states to construct
    a high-dimensional point cloud for Vietoris-Rips filtration.

    - If num_vars <= 16: evaluates the full 2^n hypercube exactly.
    - If num_vars > 16: uses WalkSAT-style biased local search + random restarts
      to sample near-optimal basins without exponential memory blowup.
    """
    rng = np.random.default_rng(seed)

    if num_vars <= 16:
        total_states = 1 << num_vars
        ints = np.arange(total_states, dtype=np.uint32)[:, None]
        bits = (ints >> np.arange(num_vars, dtype=np.uint32)) & 1
        candidates = np.where(bits == 1, 1, -1).astype(np.float32)
    else:
        # Biased stochastic sampling for larger n
        candidates = rng.choice([-1.0, 1.0], size=(num_samples * 4, num_vars)).astype(np.float32)
        var_indices = np.abs(clauses) - 1
        req_signs = np.sign(clauses)

        # Perform quick greedy/WalkSAT-like relaxation steps to reach low-energy basins
        for _ in range(num_vars * 2):
            energies = evaluate_energy(candidates, clauses)
            unsat_mask = energies > 0
            if not np.any(unsat_mask):
                break
            active_idx = np.where(unsat_mask)[0]
            rand_clause_idx = rng.integers(0, len(clauses), size=len(active_idx))
            flip_slot = rng.integers(0, 3, size=len(active_idx))
            vars_to_flip = var_indices[rand_clause_idx, flip_slot]
            candidates[active_idx, vars_to_flip] *= -1.0

        candidates = np.unique(candidates, axis=0)

    energies = evaluate_energy(candidates, clauses)

    if energy_threshold is None:
        # Keep the lowest 15% energy states (or exact solutions if abundant)
        min_e = int(np.min(energies))
        cutoff = max(min_e, int(np.percentile(energies, 15)))
    else:
        cutoff = energy_threshold

    mask = energies <= cutoff
    filtered_points = candidates[mask]
    filtered_energies = energies[mask]

    if len(filtered_points) > num_samples:
        idx = rng.choice(len(filtered_points), size=num_samples, replace=False)
        filtered_points = filtered_points[idx]
        filtered_energies = filtered_energies[idx]

    if include_energy_coord:
        # Append normalized energy as an extra topological height coordinate
        norm_energy = (filtered_energies / max(1, len(clauses)))[:, None].astype(np.float32)
        point_cloud = np.hstack([filtered_points, norm_energy])
    else:
        point_cloud = filtered_points

    return point_cloud, filtered_energies


def generate_phase_transition_suite(
    num_vars: int = 14,
    alphas: tuple[float, ...] = (2.5, 4.26, 5.5),
    output_prefix: str = "3sat_pointcloud",
    seed: int = 42,
) -> dict:
    """
    Generates point clouds across three regimes:
      1. Under-constrained (alpha = 2.5 -> single connected cluster, H0 = 1)
      2. Critical threshold (alpha = 4.26 -> shattered clusters & voids, H0/H1 spike)
      3. Over-constrained (alpha = 5.5 -> unsatisfiable, min_energy > 0)
    Saves each point cloud as a .npy file and writes a metadata summary JSON.
    """
    summary = {"num_vars": num_vars, "regimes": []}

    for idx, alpha in enumerate(alphas):
        clauses = generate_random_3sat(num_vars, alpha, seed=seed + idx)
        pc, energies = sample_landscape_point_cloud(
            num_vars=num_vars,
            clauses=clauses,
            seed=seed + idx,
        )
        filename = f"{output_prefix}_n{num_vars}_alpha{alpha:.2f}.npy"
        np.save(filename, pc)

        regime_info = {
            "alpha": alpha,
            "num_clauses": int(len(clauses)),
            "point_cloud_shape": list(pc.shape),
            "min_unsatisfied_clauses": int(np.min(energies)),
            "exact_solutions_found": int(np.sum(energies == 0)),
            "file": filename,
        }
        summary["regimes"].append(regime_info)
        print(
            f"[alpha={alpha:.2f}] Saved {filename} | Shape: {pc.shape} | "
            f"Min Energy: {regime_info['min_unsatisfied_clauses']} | "
            f"Solutions: {regime_info['exact_solutions_found']}"
        )

    meta_file = f"{output_prefix}_metadata.json"
    with open(meta_file, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate 3-SAT point clouds for TDA.")
    parser.add_argument("--vars", type=int, default=14, help="Number of Boolean variables (n)")
    parser.add_argument(
        "--alphas",
        type=float,
        nargs="+",
        default=[2.5, 4.26, 5.5],
        help="Clause-to-variable ratios to sample",
    )
    parser.add_argument("--seed", type=int, default=42, help="Random seed")
    args = parser.parse_args()

    generate_phase_transition_suite(
        num_vars=args.vars,
        alphas=tuple(args.alphas),
        seed=args.seed,
    )
