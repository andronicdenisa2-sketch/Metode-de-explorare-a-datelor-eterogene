
import argparse
from pathlib import Path
from itertools import combinations

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from sklearn.decomposition import PCA
from sklearn.ensemble import IsolationForest


# 1. Configurarea argumentelor
parser = argparse.ArgumentParser()

parser.add_argument("--input", required=True)
parser.add_argument("--output", required=True)

args = parser.parse_args()

output_dir = Path(args.output)
output_dir.mkdir(parents=True, exist_ok=True)

SEED = 42
CONTAMINATION = 0.10
N_ESTIMATORS = 200


# 2. Incarcarea datelor
df = pd.read_csv(args.input)

print("\nDimensiunea matricei:", df.shape)

df["split"] = (
    df["split"]
    .astype(str)
    .str.strip()
    .str.lower()
)

train_mask = df["split"] == "train"
test_mask = df["split"] == "test"

print("Observatii train:", train_mask.sum())
print("Observatii test:", test_mask.sum())

if train_mask.sum() != 99 or test_mask.sum() != 40:
    raise ValueError("Split temporal diferit de CP2.")


# 3. Gruparea variabilelor dupa sursa
groups = {
    "JRC": [
        "suprafata_km2"
    ],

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

results = []
all_predictions = df.copy()


# 4. PCA si Isolation Forest
for group_name, features in groups.items():

    print("\n" + "=" * 60)
    print("Grup:", group_name)
    print("=" * 60)

    X = df[features].to_numpy(dtype=float)

    if not np.isfinite(X).all():
        raise ValueError(
            f"Valori invalide in grupul {group_name}"
        )

    X_train = X[train_mask.to_numpy()]

    n_components = min(2, len(features))

    # PCA ajustata exclusiv pe train
    pca = PCA(n_components=n_components)

    pca.fit(X_train)

    X_pca = pca.transform(X)

    X_train_pca = X_pca[train_mask.to_numpy()]

    explained_variance = (
        pca.explained_variance_ratio_.sum() * 100
    )

    # Isolation Forest ajustat exclusiv pe train
    model = IsolationForest(
        n_estimators=N_ESTIMATORS,
        contamination=CONTAMINATION,
        random_state=SEED,
        n_jobs=-1
    )

    model.fit(X_train_pca)

    predictions = model.predict(X_pca)

    # -1 = anomalie, 1 = observatie normala
    anomaly_flags = (predictions == -1).astype(int)

    # Scor mai mare = observatie mai neobisnuita
    anomaly_scores = -model.decision_function(X_pca)

    all_predictions[
        f"anomalie_{group_name}"
    ] = anomaly_flags

    all_predictions[
        f"scor_{group_name}"
    ] = anomaly_scores

    # 5. Rezultate separate train/test
    for split_name in ["train", "test"]:

        mask = (
            df["split"] == split_name
        ).to_numpy()

        n_total = int(mask.sum())

        n_anomalies = int(
            anomaly_flags[mask].sum()
        )

        percentage = (
            n_anomalies / n_total * 100
        )

        results.append({
            "grup": group_name,
            "split": split_name,
            "n_observatii": n_total,
            "n_trasaturi": len(features),
            "n_componente_PCA": n_components,
            "varianta_explicata_pct": explained_variance,
            "n_anomalii": n_anomalies,
            "procent_anomalii": percentage,
            "contamination": CONTAMINATION,
            "seed": SEED
        })

        print(
            f"{split_name.upper()}: "
            f"{n_anomalies}/{n_total} anomalii "
            f"({percentage:.2f}%)"
        )

    # 6. Salvarea observatiilor anormale
    anomaly_df = df.loc[
        anomaly_flags == 1
    ].copy()

    anomaly_df["scor_anomalie"] = (
        anomaly_scores[anomaly_flags == 1]
    )

    anomaly_df = anomaly_df.sort_values(
        "scor_anomalie",
        ascending=False
    )

    anomaly_df.to_csv(
        output_dir / f"CP4_anomalii_{group_name}.csv",
        index=False
    )

    print("\nPrimele 5 anomalii:")

    print(
        anomaly_df[
            ["lac", "data", "split", "scor_anomalie"]
        ].head(5).to_string(index=False)
    )

    # 7. Reprezentarea grafica train/test
    fig, axes = plt.subplots(
        1, 2,
        figsize=(14, 6)
    )

    for ax, split_name in zip(
        axes, ["train", "test"]
    ):

        split_mask = (
            df["split"] == split_name
        ).to_numpy()

        normal = split_mask & (anomaly_flags == 0)
        anomalous = split_mask & (anomaly_flags == 1)

        if n_components == 1:
            y = np.zeros(len(df))
            ax.set_yticks([])
        else:
            y = X_pca[:, 1]
            ax.set_ylabel("PC2")

        ax.scatter(
            X_pca[normal, 0],
            y[normal],
            color="steelblue",
            alpha=0.7,
            s=45,
            label="Observatii normale"
        )

        ax.scatter(
            X_pca[anomalous, 0],
            y[anomalous],
            color="red",
            marker="X",
            s=110,
            label="Anomalii"
        )

        ax.set_xlabel("PC1")

        ax.set_title(
            f"{split_name.upper()} - "
            f"{anomalous.sum()} anomalii"
        )

        ax.grid(alpha=0.3)
        ax.legend()

    fig.suptitle(
        f"Isolation Forest - {group_name}"
    )

    plt.tight_layout()

    plt.savefig(
        output_dir /
        f"CP4_IsolationForest_{group_name}.png",
        dpi=300
    )

    plt.close()


# 8. Salvarea rezultatelor generale
results_df = pd.DataFrame(results)

results_df.to_csv(
    output_dir / "CP4_IsolationForest_metrici.csv",
    index=False
)

all_predictions.to_csv(
    output_dir / "CP4_IsolationForest_etichete.csv",
    index=False
)


# 9. Identificarea anomaliilor exclusive fuziunii
individual_columns = [
    "anomalie_JRC",
    "anomalie_ERA5_Land",
    "anomalie_MODIS"
]

all_predictions["n_surse_individuale"] = (
    all_predictions[individual_columns].sum(axis=1)
)

exclusive_mask = (
    (all_predictions["anomalie_Combinate"] == 1)
    &
    (all_predictions["n_surse_individuale"] == 0)
)

exclusive_anomalies = all_predictions.loc[
    exclusive_mask
].copy()

exclusive_anomalies = exclusive_anomalies.sort_values(
    "scor_Combinate",
    ascending=False
)

exclusive_anomalies.to_csv(
    output_dir / "CP4_anomalii_exclusive_fuziune.csv",
    index=False
)


# 10. Compararea anomaliilor intre surse
overlap_results = []

for split_name in ["train", "test"]:

    subset = all_predictions[
        all_predictions["split"] == split_name
    ]

    for group_a, group_b in combinations(groups, 2):

        a = subset[f"anomalie_{group_a}"] == 1
        b = subset[f"anomalie_{group_b}"] == 1

        intersection = int((a & b).sum())
        union = int((a | b).sum())

        jaccard = (
            intersection / union
            if union > 0 else np.nan
        )

        overlap_results.append({
            "split": split_name,
            "grup_A": group_a,
            "grup_B": group_b,
            "anomalii_comune": intersection,
            "anomalii_reuniune": union,
            "jaccard": jaccard
        })

pd.DataFrame(overlap_results).to_csv(
    output_dir / "CP4_anomalii_suprapunere.csv",
    index=False
)


# 11. Grafic comparativ
comparison = results_df.pivot(
    index="grup",
    columns="split",
    values="procent_anomalii"
).reindex(list(groups.keys()))

ax = comparison[["train", "test"]].plot(
    kind="bar",
    figsize=(10, 6),
    color=["steelblue", "orange"]
)

ax.set_ylabel("Procent anomalii (%)")
ax.set_xlabel("Sursa")
ax.set_title(
    "Isolation Forest - surse individuale vs. combinate"
)

plt.xticks(rotation=0)
plt.grid(axis="y", alpha=0.3)
plt.tight_layout()

plt.savefig(
    output_dir / "CP4_IsolationForest_comparatie.png",
    dpi=300
)

plt.close()


# 12. Afisarea rezultatelor finale
print("\n" + "=" * 60)
print("REZULTATE FINALE")
print("=" * 60)

print(
    results_df[
        [
            "grup",
            "split",
            "n_observatii",
            "n_anomalii",
            "procent_anomalii"
        ]
    ].to_string(index=False)
)

print("\nAnomalii exclusive datelor combinate:")
print("Total:", len(exclusive_anomalies))

print(
    "Train:",
    (exclusive_anomalies["split"] == "train").sum()
)

print(
    "Test:",
    (exclusive_anomalies["split"] == "test").sum()
)

if not exclusive_anomalies.empty:

    print(
        exclusive_anomalies[
            ["lac", "data", "split", "scor_Combinate"]
        ].to_string(index=False)
    )

print("\nRezultatele au fost salvate in:")
print(output_dir.resolve())
