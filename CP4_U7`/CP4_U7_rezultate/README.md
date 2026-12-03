
# Analiza de ablație

## Obiectiv

Evaluarea contribuției fiecărei surse de date la identificarea clusterelor și anomaliilor, prin eliminarea succesivă a surselor JRC, ERA5-Land și MODIS.

## Metodologie

- PCA cu două componente principale;
- K-means pentru k = 2–6;
- Isolation Forest cu contamination = 10%;
- Compararea rezultatelor prin Silhouette, ARI și Jaccard.

## Rezultate

| Configurație | k optim | Silhouette optim | ARI test (k=2) | Jaccard test |
|---|---:|---:|---:|---:|
| Combinate | 2 | 0.4763 | 1.0000 | 1.0000 |
| Fără JRC | 2 | 0.4967 | 1.0000 | 0.5833 |
| Fără ERA5-Land | 4 | 0.5073 | 1.0000 | 0.2500 |
| Fără MODIS | 3 | 0.4053 | -0.0257 | 0.5833 |

## Fișiere generate

- `CP4_ablatie_rezultate.csv` – rezultatele comparative;
- `CP4_ablatie_sensibilitate_k.csv` – evaluarea parametrului k;
- `CP4_ablatie_anomalii.csv` – rezultatele detectării anomaliilor;
- `CP4_ablatie_matrice_anomalii.csv` – persistența anomaliilor;
- Fișiere PNG – reprezentările grafice ale rezultatelor.

## Concluzii

Eliminarea MODIS produce cea mai mare modificare a structurii clusterelor, iar eliminarea ERA5-Land influențează cel mai mult selecția anomaliilor.

Observația Techirghiol – august 2020 este detectată drept anomalie numai atunci când toate cele trei surse sunt integrate.

Rezultatele evidențiază complementaritatea surselor în configurația experimentală analizată. Analiza de ablație nu a fost repetată prin bootstrap.
