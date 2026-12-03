
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from sklearn.decomposition import PCA
from sklearn.cluster import KMeans
from sklearn.ensemble import IsolationForest
from sklearn.metrics import (
    silhouette_score,
    adjusted_rand_score,
    jaccard_score
)

parser = argparse.ArgumentParser()
parser.add_argument("--input", required=True)
parser.add_argument("--output", required=True)
args = parser.parse_args()

output = Path(args.output)
output.mkdir(parents=True, exist_ok=True)

SEED = 42
CONTAMINATION = 0.10

df = pd.read_csv(args.input)

train = df[df["split"] == "train"].copy().reset_index(drop=True)
test = df[df["split"] == "test"].copy().reset_index(drop=True)

JRC = ["suprafata_km2"]

ERA5 = [
    "temperatura_medie_c",
    "precipitatii_totale_mm"
]

MODIS = [
    "lst_zi_c",
    "lst_noapte_c"
]

configuratii = {
    "Combinate": JRC + ERA5 + MODIS,
    "Fara_JRC": ERA5 + MODIS,
    "Fara_ERA5": JRC + MODIS,
    "Fara_MODIS": JRC + ERA5
}

anomalii_exclusive = [
    ("Amara", "2016-03"),
    ("Techirghiol", "2018-04"),
    ("Techirghiol", "2018-08"),
    ("Techirghiol", "2020-08")
]

rezultate = []
rezultate_k = []
rezultate_anomalii = []
predictii = {}

print(f"Observatii train: {len(train)}")
print(f"Observatii test: {len(test)}")

for nume, coloane in configuratii.items():

    print("\n" + "=" * 60)
    print(f"Configuratie: {nume}")
    print("=" * 60)

    X_train = train[coloane].to_numpy()
    X_test = test[coloane].to_numpy()

    # PCA ajustat exclusiv pe train
    pca = PCA(n_components=2)

    Z_train = pca.fit_transform(X_train)
    Z_test = pca.transform(X_test)

    varianta = pca.explained_variance_ratio_.sum() * 100

    # Evaluarea sensibilitatii la k
    scoruri = {}

    for k in range(2, 7):

        model = KMeans(
            n_clusters=k,
            random_state=SEED,
            n_init=20
        )

        labels = model.fit_predict(Z_train)
        scor = silhouette_score(Z_train, labels)

        scoruri[k] = scor

        rezultate_k.append({
            "configuratie": nume,
            "k": k,
            "silhouette": scor,
            "inertia": model.inertia_
        })

        print(f"k={k} | Silhouette={scor:.4f}")

    k_optim = max(scoruri, key=scoruri.get)

    # Model cu k optim
    model_optim = KMeans(
        n_clusters=k_optim,
        random_state=SEED,
        n_init=20
    )

    labels_optim = model_optim.fit_predict(Z_train)

    # Comparatie controlata cu acelasi k=2
    model_fix = KMeans(
        n_clusters=2,
        random_state=SEED,
        n_init=20
    )

    labels_train = model_fix.fit_predict(Z_train)
    labels_test = model_fix.predict(Z_test)

    sil_train = silhouette_score(Z_train, labels_train)

    sil_test = (
        silhouette_score(Z_test, labels_test)
        if 1 < len(np.unique(labels_test)) < len(labels_test)
        else np.nan
    )

    # Detectarea anomaliilor in spatiul PCA
    iso = IsolationForest(
        n_estimators=200,
        contamination=CONTAMINATION,
        random_state=SEED,
        n_jobs=-1
    )

    iso.fit(Z_train)

    anom_train = iso.predict(Z_train) == -1
    anom_test = iso.predict(Z_test) == -1

    scor_train = -iso.decision_function(Z_train)
    scor_test = -iso.decision_function(Z_test)

    predictii[nume] = {
        "labels_train": labels_train,
        "labels_test": labels_test,
        "anom_train": anom_train,
        "anom_test": anom_test
    }

    # Comparatie cu toate sursele
    referinta = predictii["Combinate"]

    ari_train = adjusted_rand_score(
        referinta["labels_train"],
        labels_train
    )

    ari_test = adjusted_rand_score(
        referinta["labels_test"],
        labels_test
    )

    jaccard_train = jaccard_score(
        referinta["anom_train"],
        anom_train,
        zero_division=0
    )

    jaccard_test = jaccard_score(
        referinta["anom_test"],
        anom_test,
        zero_division=0
    )

    rezultate.append({
        "configuratie": nume,
        "n_trasaturi": len(coloane),
        "varianta_explicata_pct": varianta,
        "k_optim": k_optim,
        "silhouette_optim": scoruri[k_optim],
        "silhouette_k2_train": sil_train,
        "silhouette_k2_test": sil_test,
        "ARI_train_vs_combinate": ari_train,
        "ARI_test_vs_combinate": ari_test,
        "anomalii_train": int(anom_train.sum()),
        "anomalii_test": int(anom_test.sum()),
        "Jaccard_train_vs_combinate": jaccard_train,
        "Jaccard_test_vs_combinate": jaccard_test
    })

    # Verificarea anomaliilor exclusive
    for lac, data in anomalii_exclusive:

        for split, subset, anom, scor in [
            ("train", train, anom_train, scor_train),
            ("test", test, anom_test, scor_test)
        ]:

            mask = (
                (subset["lac"] == lac) &
                (subset["data"].astype(str).str[:7] == data)
            )

            for idx in np.flatnonzero(mask.to_numpy()):

                rezultate_anomalii.append({
                    "lac": lac,
                    "data": data,
                    "split": split,
                    "configuratie": nume,
                    "anomalie": int(anom[idx]),
                    "scor_anomalie": scor[idx]
                })

    print(f"Varianta explicata: {varianta:.2f}%")
    print(f"k optim: {k_optim}")
    print(f"Silhouette optim: {scoruri[k_optim]:.4f}")
    print(f"ARI train: {ari_train:.4f}")
    print(f"ARI test: {ari_test:.4f}")
    print(f"Anomalii train: {anom_train.sum()}")
    print(f"Anomalii test: {anom_test.sum()}")

    # Grafic clustering
    plt.figure(figsize=(9, 6))

    plt.scatter(
        Z_train[:, 0],
        Z_train[:, 1],
        c=labels_optim,
        cmap="tab10",
        alpha=0.8
    )

    plt.scatter(
        model_optim.cluster_centers_[:, 0],
        model_optim.cluster_centers_[:, 1],
        c="black",
        marker="X",
        s=180,
        label="Centroizi"
    )

    plt.xlabel("PC1")
    plt.ylabel("PC2")
    plt.title(
        f"Ablatie - {nume}\n"
        f"k={k_optim}, Silhouette={scoruri[k_optim]:.4f}"
    )

    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()

    plt.savefig(
        output / f"CP4_ablatie_clustering_{nume}.png",
        dpi=300
    )

    plt.close()

# Salvarea rezultatelor
rez = pd.DataFrame(rezultate)
rez_k = pd.DataFrame(rezultate_k)
rez_anom = pd.DataFrame(rezultate_anomalii)

rez.to_csv(
    output / "CP4_ablatie_rezultate.csv",
    index=False
)

rez_k.to_csv(
    output / "CP4_ablatie_sensibilitate_k.csv",
    index=False
)

rez_anom.to_csv(
    output / "CP4_ablatie_anomalii.csv",
    index=False
)

# Grafic comparativ Silhouette
rez.set_index("configuratie")[
    ["silhouette_k2_train", "silhouette_k2_test"]
].plot(
    kind="bar",
    figsize=(10, 6)
)

plt.title("Ablatie pe surse - Silhouette (k=2)")
plt.ylabel("Silhouette Score")
plt.xlabel("Configuratie")
plt.xticks(rotation=0)
plt.legend(["Train", "Test"])
plt.grid(axis="y", alpha=0.3)
plt.tight_layout()

plt.savefig(
    output / "CP4_ablatie_silhouette.png",
    dpi=300
)

plt.close()

# Grafic comparativ ARI
rez.set_index("configuratie")[
    ["ARI_train_vs_combinate", "ARI_test_vs_combinate"]
].plot(
    kind="bar",
    figsize=(10, 6)
)

plt.title("Ablatie - Similaritatea clusterelor fata de fuziune")
plt.ylabel("Adjusted Rand Index")
plt.xlabel("Configuratie")
plt.xticks(rotation=0)
plt.legend(["Train", "Test"])
plt.grid(axis="y", alpha=0.3)
plt.tight_layout()

plt.savefig(
    output / "CP4_ablatie_ARI.png",
    dpi=300
)

plt.close()

# Grafic sensibilitate la k
plt.figure(figsize=(10, 6))

for nume in configuratii:

    subset = rez_k[rez_k["configuratie"] == nume]

    plt.plot(
        subset["k"],
        subset["silhouette"],
        marker="o",
        label=nume
    )

plt.xlabel("Numar de clustere (k)")
plt.ylabel("Silhouette Score")
plt.title("Ablatie - Sensibilitatea la numarul de clustere")
plt.xticks(range(2, 7))
plt.legend()
plt.grid(alpha=0.3)
plt.tight_layout()

plt.savefig(
    output / "CP4_ablatie_sensibilitate_k.png",
    dpi=300
)

plt.close()

# Matricea anomaliilor exclusive
if not rez_anom.empty:

    matrice = rez_anom.pivot_table(
        index=["lac", "data", "split"],
        columns="configuratie",
        values="anomalie",
        aggfunc="max"
    )

    matrice = matrice.reindex(
        columns=list(configuratii.keys())
    )

    matrice.to_csv(
        output / "CP4_ablatie_matrice_anomalii.csv"
    )

    fig, ax = plt.subplots(figsize=(10, 5))

    ax.imshow(
        matrice.to_numpy(),
        cmap="RdYlGn_r",
        vmin=0,
        vmax=1,
        aspect="auto"
    )

    ax.set_xticks(range(len(matrice.columns)))
    ax.set_xticklabels(matrice.columns)

    ax.set_yticks(range(len(matrice.index)))
    ax.set_yticklabels([
        f"{lac} {data} ({split})"
        for lac, data, split in matrice.index
    ])

    for i in range(len(matrice.index)):
        for j in range(len(matrice.columns)):

            valoare = matrice.iloc[i, j]

            text = (
                "N/A" if pd.isna(valoare)
                else "Anomalie" if valoare == 1
                else "Normal"
            )

            ax.text(
                j, i, text,
                ha="center",
                va="center"
            )

    ax.set_title(
        "Persistenta anomaliilor dupa eliminarea surselor"
    )

    plt.tight_layout()

    plt.savefig(
        output / "CP4_ablatie_matrice_anomalii.png",
        dpi=300
    )

    plt.close()

    print("\nMATRICE ANOMALII")
    print(matrice.to_string())

print("\n" + "=" * 60)
print("REZULTATE FINALE")
print("=" * 60)

print(rez.round(4).to_string(index=False))

print("\nRezultatele au fost salvate in:")
print(output.resolve())
