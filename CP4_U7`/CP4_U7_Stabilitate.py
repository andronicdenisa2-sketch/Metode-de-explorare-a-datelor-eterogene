
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from sklearn.decomposition import PCA
from sklearn.cluster import KMeans
from sklearn.ensemble import IsolationForest
from sklearn.metrics import (
    adjusted_rand_score,
    silhouette_score,
    jaccard_score
)
from threadpoolctl import threadpool_limits


# 1. Configurare
parser = argparse.ArgumentParser()

parser.add_argument("--input", required=True)
parser.add_argument("--output", required=True)
parser.add_argument("--bootstrap", type=int, default=100)

args = parser.parse_args()

output_dir = Path(args.output)
output_dir.mkdir(parents=True, exist_ok=True)

SEED = 42
SEEDS = [42, 123, 2026]
CONTAMINATIONS = [0.05, 0.10, 0.15]

N_BOOTSTRAP = args.bootstrap
N_ESTIMATORS = 200

groups = {
    "JRC": ["suprafata_km2"],

    "ERA5_Land": [
        "temperatura_medie_c",
        "precipitatii_totale_mm"
    ],

    "MODIS": [
        "lst_zi_c",
        "lst_noapte_c"
    ],

    "Combinate": [
        "suprafata_km2",
        "temperatura_medie_c",
        "precipitatii_totale_mm",
        "lst_zi_c",
        "lst_noapte_c"
    ]
}

optimal_k = {
    "JRC": 3,
    "ERA5_Land": 3,
    "MODIS": 2,
    "Combinate": 2
}


# 2. Incarcarea datelor
df = pd.read_csv(args.input)

df["split"] = (
    df["split"]
    .astype(str)
    .str.strip()
    .str.lower()
)

train_mask = df["split"].eq("train").to_numpy()
test_mask = df["split"].eq("test").to_numpy()

n_train = int(train_mask.sum())

print("Observatii train:", n_train)
print("Observatii test:", test_mask.sum())

if n_train != 99 or test_mask.sum() != 40:
    raise ValueError("Split temporal diferit de CP2.")

if N_BOOTSTRAP < 2:
    raise ValueError("Sunt necesare minimum 2 rulari.")


# 3. Functii auxiliare
def safe_silhouette(X, labels):

    n_labels = len(np.unique(labels))

    if 1 < n_labels < len(X):
        return silhouette_score(X, labels)

    return np.nan


def fit_models(X, indices, group, seed,
               contamination=0.10):

    n_components = min(2, X.shape[1])

    pca = PCA(n_components=n_components)

    pca.fit(X[indices])

    Z = pca.transform(X)

    kmeans = KMeans(
        n_clusters=optimal_k[group],
        n_init=20,
        random_state=seed
    )

    kmeans.fit(Z[indices])

    labels = kmeans.predict(Z)

    isolation = IsolationForest(
        n_estimators=N_ESTIMATORS,
        contamination=contamination,
        random_state=seed,
        n_jobs=1
    )

    isolation.fit(Z[indices])

    anomalies = (
        isolation.predict(Z) == -1
    ).astype(int)

    return Z, labels, anomalies


# 4. Modele de referinta
train_indices = np.flatnonzero(train_mask)

reference = {}
matrices = {}

with threadpool_limits(limits=1):

    for group, features in groups.items():

        X = df[features].to_numpy(dtype=float)

        if not np.isfinite(X).all():
            raise ValueError(
                f"Valori invalide: {group}"
            )

        matrices[group] = X

        Z, labels, anomalies = fit_models(
            X,
            train_indices,
            group,
            SEED
        )

        reference[group] = {
            "labels": labels,
            "anomalies": anomalies,
            "Z": Z
        }


# 5. Stabilitate la bootstrap
rng = np.random.default_rng(SEED)

bootstrap_results = []

anomaly_counts = {
    group: np.zeros(len(df), dtype=int)
    for group in groups
}

exclusive_counts = np.zeros(
    len(df), dtype=int
)

print("\nAnaliza bootstrap...")

with threadpool_limits(limits=1):

    for b in range(N_BOOTSTRAP):

        sampled_indices = rng.choice(
            train_indices,
            size=n_train,
            replace=True
        )

        seed = int(
            rng.integers(0, 2**31 - 1)
        )

        current_anomalies = {}

        for group, X in matrices.items():

            Z, labels, anomalies = fit_models(
                X,
                sampled_indices,
                group,
                seed
            )

            current_anomalies[group] = anomalies

            anomaly_counts[group] += anomalies

            ref_labels = reference[group]["labels"]
            ref_anomalies = reference[group]["anomalies"]

            for split, mask in [
                ("train", train_mask),
                ("test", test_mask)
            ]:

                ari = adjusted_rand_score(
                    ref_labels[mask],
                    labels[mask]
                )

                silhouette = safe_silhouette(
                    Z[mask],
                    labels[mask]
                )

                jaccard = jaccard_score(
                    ref_anomalies[mask],
                    anomalies[mask],
                    zero_division=0
                )

                bootstrap_results.append({
                    "rulare": b + 1,
                    "seed": seed,
                    "grup": group,
                    "split": split,
                    "k": optimal_k[group],
                    "ARI": ari,
                    "silhouette": silhouette,
                    "Jaccard": jaccard
                })

        exclusive = (
            (current_anomalies["Combinate"] == 1)
            & (current_anomalies["JRC"] == 0)
            & (current_anomalies["ERA5_Land"] == 0)
            & (current_anomalies["MODIS"] == 0)
        )

        exclusive_counts += exclusive.astype(int)

        if (b + 1) % 10 == 0:
            print(
                f"Bootstrap: {b + 1}/{N_BOOTSTRAP}"
            )


# 6. Salvarea metricilor bootstrap
bootstrap_df = pd.DataFrame(
    bootstrap_results
)

bootstrap_df.to_csv(
    output_dir / "CP4_bootstrap_rulari.csv",
    index=False
)

summary = []

for (group, split), subset in bootstrap_df.groupby(
    ["grup", "split"]
):

    for metric in [
        "ARI",
        "silhouette",
        "Jaccard"
    ]:

        values = subset[metric].dropna()

        if values.empty:
            continue

        summary.append({
            "grup": group,
            "split": split,
            "metrica": metric,
            "medie": values.mean(),
            "std": values.std(),
            "percentila_2_5": values.quantile(0.025),
            "percentila_97_5": values.quantile(0.975),
            "n_rulari": len(values)
        })

summary_df = pd.DataFrame(summary)

summary_df.to_csv(
    output_dir / "CP4_bootstrap_metrici.csv",
    index=False
)


# 7. Persistenta anomaliilor
persistence = df.copy()

for group in groups:

    persistence[
        f"frecventa_{group}"
    ] = anomaly_counts[group] / N_BOOTSTRAP

persistence["frecventa_exclusiva"] = (
    exclusive_counts / N_BOOTSTRAP
)

reference_exclusive = (
    (reference["Combinate"]["anomalies"] == 1)
    & (reference["JRC"]["anomalies"] == 0)
    & (reference["ERA5_Land"]["anomalies"] == 0)
    & (reference["MODIS"]["anomalies"] == 0)
)

persistence["exclusiva_referinta"] = (
    reference_exclusive.astype(int)
)

persistence.to_csv(
    output_dir / "CP4_persistenta_anomalii.csv",
    index=False
)

exclusive_df = persistence.loc[
    reference_exclusive
].copy()

exclusive_df.to_csv(
    output_dir /
    "CP4_stabilitate_anomalii_exclusive.csv",
    index=False
)


# 8. Stabilitate la seed-uri si contamination
seed_results = []
sensitivity_results = []

print("\nAnaliza seed-uri si contamination...")

with threadpool_limits(limits=1):

    for seed in SEEDS:

        for contamination in CONTAMINATIONS:

            current = {}

            for group, X in matrices.items():

                Z, labels, anomalies = fit_models(
                    X,
                    train_indices,
                    group,
                    seed,
                    contamination
                )

                current[group] = anomalies

                for split, mask in [
                    ("train", train_mask),
                    ("test", test_mask)
                ]:

                    seed_results.append({
                        "grup": group,
                        "split": split,
                        "seed": seed,
                        "contamination": contamination,
                        "ARI": adjusted_rand_score(
                            reference[group]["labels"][mask],
                            labels[mask]
                        ),
                        "silhouette": safe_silhouette(
                            Z[mask],
                            labels[mask]
                        ),
                        "Jaccard": jaccard_score(
                            reference[group]["anomalies"][mask],
                            anomalies[mask],
                            zero_division=0
                        ),
                        "n_anomalii": int(
                            anomalies[mask].sum()
                        )
                    })

            exclusive = (
                (current["Combinate"] == 1)
                & (current["JRC"] == 0)
                & (current["ERA5_Land"] == 0)
                & (current["MODIS"] == 0)
            )

            for idx in np.flatnonzero(
                reference_exclusive
            ):

                sensitivity_results.append({
                    "lac": df.iloc[idx]["lac"],
                    "data": df.iloc[idx]["data"],
                    "split": df.iloc[idx]["split"],
                    "seed": seed,
                    "contamination": contamination,
                    "anomalie_combinata": int(
                        current["Combinate"][idx]
                    ),
                    "anomalie_exclusiva": int(
                        exclusive[idx]
                    )
                })

pd.DataFrame(seed_results).to_csv(
    output_dir / "CP4_stabilitate_seed.csv",
    index=False
)

pd.DataFrame(sensitivity_results).to_csv(
    output_dir / "CP4_sensibilitate_anomalii.csv",
    index=False
)


# 9. Grafice comparative bootstrap
for metric in ["ARI", "silhouette", "Jaccard"]:

    fig, axes = plt.subplots(
        1, 2,
        figsize=(13, 5),
        sharey=True
    )

    for ax, split in zip(
        axes, ["train", "test"]
    ):

        values = [
            bootstrap_df.loc[
                (bootstrap_df["grup"] == group)
                & (bootstrap_df["split"] == split),
                metric
            ].dropna().to_numpy()
            for group in groups
        ]

        ax.boxplot(
            values,
            showmeans=True
        )

        ax.set_xticks(
            range(1, len(groups) + 1)
        )

        ax.set_xticklabels(
            list(groups.keys())
        )

        ax.set_title(split.upper())
        ax.set_ylabel(metric)
        ax.grid(axis="y", alpha=0.3)

    fig.suptitle(
        f"Stabilitate bootstrap - {metric}"
    )

    plt.tight_layout()

    plt.savefig(
        output_dir /
        f"CP4_bootstrap_{metric}.png",
        dpi=300
    )

    plt.close()


# 10. Graficul anomaliilor exclusive
if not exclusive_df.empty:

    labels = (
        exclusive_df["lac"].astype(str)
        + "\n"
        + exclusive_df["data"].astype(str)
    )

    x = np.arange(len(exclusive_df))

    fig, ax = plt.subplots(
        figsize=(10, 6)
    )

    ax.bar(
        x - 0.18,
        exclusive_df["frecventa_Combinate"] * 100,
        width=0.36,
        label="Anomalie combinata",
        color="steelblue"
    )

    ax.bar(
        x + 0.18,
        exclusive_df["frecventa_exclusiva"] * 100,
        width=0.36,
        label="Anomalie exclusiva",
        color="orange"
    )

    ax.set_xticks(x)
    ax.set_xticklabels(labels)

    ax.set_ylabel("Frecventa detectiei (%)")
    ax.set_ylim(0, 105)

    ax.set_title(
        "Persistenta anomaliilor la bootstrap"
    )

    ax.legend()
    ax.grid(axis="y", alpha=0.3)

    plt.tight_layout()

    plt.savefig(
        output_dir /
        "CP4_persistenta_anomalii.png",
        dpi=300
    )

    plt.close()


# 11. Rezultate finale
print("\n" + "=" * 60)
print("REZULTATE BOOTSTRAP")
print("=" * 60)

print(
    summary_df.round(4).to_string(index=False)
)

print("\nSTABILITATE ANOMALII EXCLUSIVE")

print(
    exclusive_df[
        [
            "lac",
            "data",
            "split",
            "frecventa_Combinate",
            "frecventa_exclusiva"
        ]
    ].round(4).to_string(index=False)
)

print("\nRezultatele au fost salvate in:")
print(output_dir.resolve())
