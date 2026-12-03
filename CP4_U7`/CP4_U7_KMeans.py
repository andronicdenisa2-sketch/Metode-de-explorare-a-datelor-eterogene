
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from sklearn.decomposition import PCA
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score

# Configurarea argumentelor
parser = argparse.ArgumentParser()

parser.add_argument("--input", required=True)
parser.add_argument("--output", required=True)

args = parser.parse_args()

output_dir = Path(args.output)
output_dir.mkdir(parents=True, exist_ok=True)

SEED = 42
K_VALUES = range(2, 7)

# 1. Incarcarea datelor
df = pd.read_csv(args.input)

print("\nColoane disponibile:")
print(df.columns.tolist())

print("\nDimensiunea matricei initiale:", df.shape)

# 2. Selectarea setului de antrenare
if "split" in df.columns:
    train = df[
        df["split"].astype(str).str.strip().str.lower() == "train"
    ].copy()

elif "an" in df.columns:
    train = df[pd.to_numeric(df["an"]) < 2020].copy()

elif "year" in df.columns:
    train = df[pd.to_numeric(df["year"]) < 2020].copy()

elif "data" in df.columns:
    dates = pd.to_datetime(df["data"], errors="raise")
    train = df[dates.dt.year < 2020].copy()

else:
    raise ValueError(
        "Nu a fost identificata coloana pentru split-ul temporal."
    )

train = train.reset_index(drop=True)

print("Observatii train:", len(train))

if len(train) != 99:
    raise ValueError(
        f"Se asteptau 99 observatii train, dar exista {len(train)}."
    )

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

all_results = []
best_results = []

cluster_assignments = train.copy()

# 4. PCA si clustering pentru fiecare grup
for group_name, features in groups.items():

    print("\n" + "=" * 50)
    print("Grup:", group_name)
    print("=" * 50)

    missing = [
        col for col in features
        if col not in train.columns
    ]

    if missing:
        raise ValueError(
            f"Coloane lipsa pentru {group_name}: {missing}"
        )

    X = train[features].to_numpy(dtype=float)

    if not np.isfinite(X).all():
        raise ValueError(
            f"Valori invalide in grupul {group_name}"
        )

    # Maximum doua componente PCA
    n_components = min(2, X.shape[1])

    pca = PCA(n_components=n_components)

    X_pca = pca.fit_transform(X)

    explained_variance = (
        pca.explained_variance_ratio_.sum() * 100
    )

    best_score = -np.inf
    best_k = None
    best_labels = None
    best_model = None

    group_results = []

    # 5. Evaluarea valorilor k
    for k in K_VALUES:

        model = KMeans(
            n_clusters=k,
            random_state=SEED,
            n_init=20
        )

        labels = model.fit_predict(X_pca)

        n_labels = len(np.unique(labels))

        if n_labels != k:
            print(f"k={k}: numar insuficient de clustere distincte")
            continue

        score = silhouette_score(X_pca, labels)

        result = {
            "grup": group_name,
            "n_observatii": len(X),
            "n_trasaturi": len(features),
            "n_componente_PCA": n_components,
            "varianta_explicata_pct": explained_variance,
            "k": k,
            "seed": SEED,
            "silhouette": score,
            "inertia": model.inertia_
        }

        all_results.append(result)
        group_results.append(result)

        print(
            f"k={k} | "
            f"Silhouette={score:.4f} | "
            f"Inertia={model.inertia_:.4f}"
        )

        if score > best_score:
            best_score = score
            best_k = k
            best_labels = labels.copy()
            best_model = model

    if best_model is None:
        raise ValueError(
            f"Nu exista o configuratie valida pentru {group_name}"
        )

    print(f"\nCel mai bun k: {best_k}")
    print(f"Silhouette maxim: {best_score:.4f}")

    best_results.append({
        "grup": group_name,
        "n_observatii": len(X),
        "n_trasaturi": len(features),
        "n_componente_PCA": n_components,
        "varianta_explicata_pct": explained_variance,
        "k_optim": best_k,
        "silhouette_maxim": best_score
    })

    cluster_assignments[
        f"cluster_{group_name}"
    ] = best_labels

    # 6. Distributia clusterelor
    distribution = (
        pd.Series(best_labels, name="cluster")
        .value_counts()
        .sort_index()
        .rename("n_observatii")
        .reset_index()
    )

    distribution.to_csv(
        output_dir / f"CP4_distributie_{group_name}.csv",
        index=False
    )

    # 7. Graficul Silhouette pentru fiecare k
    metrics = pd.DataFrame(group_results)

    plt.figure(figsize=(8, 5))

    plt.plot(
        metrics["k"],
        metrics["silhouette"],
        marker="o",
        linewidth=2
    )

    plt.axvline(
        best_k,
        linestyle="--",
        color="red",
        label=f"k optim = {best_k}"
    )

    plt.xlabel("Numar de clustere (k)")
    plt.ylabel("Silhouette Score")
    plt.title(f"Evaluare K-means - {group_name}")
    plt.xticks(list(K_VALUES))
    plt.grid(alpha=0.3)
    plt.legend()
    plt.tight_layout()

    plt.savefig(
        output_dir / f"CP4_silhouette_{group_name}.png",
        dpi=300
    )

    plt.close()

    # 8. Reprezentarea clusterelor
    plt.figure(figsize=(9, 6))

    centers = best_model.cluster_centers_

    if n_components == 1:

        # JRC: reprezentare unidimensionala
        plt.scatter(
            X_pca[:, 0],
            np.zeros(len(X_pca)),
            c=best_labels,
            cmap="tab10",
            s=65,
            alpha=0.8
        )

        plt.scatter(
            centers[:, 0],
            np.zeros(len(centers)),
            marker="X",
            color="black",
            s=180,
            label="Centroizi"
        )

        plt.yticks([])
        plt.xlabel("PC1")

    else:

        plt.scatter(
            X_pca[:, 0],
            X_pca[:, 1],
            c=best_labels,
            cmap="tab10",
            s=65,
            alpha=0.8
        )

        plt.scatter(
            centers[:, 0],
            centers[:, 1],
            marker="X",
            color="black",
            s=180,
            label="Centroizi"
        )

        plt.xlabel("PC1")
        plt.ylabel("PC2")

    plt.title(
        f"K-means - {group_name}\n"
        f"k={best_k}, Silhouette={best_score:.4f}"
    )

    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()

    plt.savefig(
        output_dir / f"CP4_clustere_{group_name}.png",
        dpi=300
    )

    plt.close()

# 9. Salvarea rezultatelor finale
results_df = pd.DataFrame(all_results)
best_df = pd.DataFrame(best_results)

results_df.to_csv(
    output_dir / "CP4_KMeans_metrici.csv",
    index=False
)

best_df.to_csv(
    output_dir / "CP4_KMeans_comparatie.csv",
    index=False
)

cluster_assignments.to_csv(
    output_dir / "CP4_KMeans_etichete.csv",
    index=False
)

# 10. Grafic comparativ intre surse
plt.figure(figsize=(9, 6))

bars = plt.bar(
    best_df["grup"],
    best_df["silhouette_maxim"],
    color=["steelblue", "orange", "green", "purple"]
)

for bar, score, k in zip(
    bars,
    best_df["silhouette_maxim"],
    best_df["k_optim"]
):
    plt.annotate(
        f"{score:.4f}\nk={k}",
        (
            bar.get_x() + bar.get_width() / 2,
            bar.get_height()
        ),
        xytext=(0, 5),
        textcoords="offset points",
        ha="center"
    )

plt.ylabel("Silhouette Score")
plt.title("Comparatie K-means: surse individuale vs. combinate")
plt.ylim(-1, 1.15)
plt.grid(axis="y", alpha=0.3)
plt.tight_layout()

plt.savefig(
    output_dir / "CP4_KMeans_comparatie.png",
    dpi=300
)

plt.close()

# 11. Afisarea rezultatelor
print("\n" + "=" * 60)
print("REZULTATE FINALE")
print("=" * 60)

print(best_df.to_string(index=False))

print("\nRezultatele au fost salvate in:")
print(output_dir.resolve())