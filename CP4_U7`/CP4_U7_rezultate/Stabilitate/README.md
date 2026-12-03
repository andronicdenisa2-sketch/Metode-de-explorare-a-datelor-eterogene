
# Stabilitatea rezultatelor

## Obiectiv

Evaluarea robusteții clusterelor și anomaliilor identificate pentru sursele individuale și datele combinate.

## Metodologie

- Bootstrap cu 100 de rulări;
- Evaluarea sensibilității la seed-uri;
- Evaluarea sensibilității la parametrul contamination;
- Calcularea metricilor ARI, Silhouette și Jaccard;
- Determinarea intervalelor percentile de 95%.

## Rezultate medii pe setul test

| Configurație | ARI | Silhouette | Jaccard |
|---|---:|---:|---:|
| JRC | 0.9657 | 0.8604 | 0.7960 |
| ERA5-Land | 0.7981 | 0.3609 | 0.8122 |
| MODIS | 0.9244 | 0.5527 | 0.7928 |
| Combinate | 0.8913 | 0.4256 | 0.7997 |

## Persistența anomaliilor exclusive

| Lac | Data | Frecvență combinată | Frecvență exclusivă |
|---|---|---:|---:|
| Amara | 2016-03 | 82% | 18% |
| Techirghiol | 2018-04 | 75% | 38% |
| Techirghiol | 2018-08 | 62% | 40% |
| Techirghiol | 2020-08 | 78% | 66% |

## Conținutul directorului

- Rezultatele experimentelor bootstrap;
- Graficele distribuțiilor ARI, Silhouette și Jaccard;
- Analiza sensibilității la parametri;
- Evaluarea persistenței anomaliilor exclusive.

## Concluzii

JRC prezintă cea mai ridicată stabilitate a clusterelor, iar datele combinate obțin rezultate stabile pe setul test.

Anomalia Techirghiol – august 2020 prezintă cea mai ridicată persistență a caracterului exclusiv (66%).

Rezultatele trebuie interpretate ținând cont de numărul redus de observații și de posibila dependență temporală a datelor.
