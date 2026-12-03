
# Clustering – K-means

## Obiectiv

Identificarea structurilor existente în date și compararea clusterelor obținute pentru sursele individuale și datele combinate.

## Metodologie

- PCA pentru reprezentarea datelor;
- K-means pentru k = 2–6;
- Selectarea numărului optim de clustere prin Silhouette Score.

## Rezultate

| Configurație | k optim | Silhouette Score |
|---|---:|---:|
| JRC | 3 | 0.9232 |
| ERA5-Land | 3 | 0.4408 |
| MODIS | 2 | 0.5909 |
| Combinate | 2 | 0.4763 |

Pentru datele combinate, primele două componente PCA păstrează 82.34% din varianța totală.

## Conținutul directorului

- Rezultatele algoritmului K-means;
- Graficele clusterelor;
- Evaluarea numărului optim de clustere;
- Comparația coeficienților Silhouette.

## Concluzii

JRC prezintă cea mai bună separare a clusterelor, posibil datorită diferențelor dintre suprafețele lacurilor.

Datele combinate formează două clustere și permit caracterizarea observațiilor prin integrarea informațiilor hidrologice, meteorologice și termice.
