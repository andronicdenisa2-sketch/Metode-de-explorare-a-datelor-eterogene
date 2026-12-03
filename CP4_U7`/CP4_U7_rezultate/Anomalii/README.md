
# Anomalii – Isolation Forest

## Obiectiv

Detectarea anomaliilor pentru sursele individuale JRC, ERA5-Land și MODIS, comparativ cu datele combinate.

## Rezultate

| Configurație | Anomalii train | Anomalii test |
|---|---:|---:|
| JRC | 10 | 7 |
| ERA5-Land | 10 | 10 |
| MODIS | 10 | 13 |
| Combinate | 10 | 9 |

## Anomalii exclusive datelor combinate

- Amara – martie 2016;
- Techirghiol – aprilie 2018;
- Techirghiol – august 2018;
- Techirghiol – august 2020.

## Conținutul directorului

- Rezultatele algoritmului Isolation Forest;
- Scorurile de anomalie;
- Grafice comparative;
- Anomaliile exclusive datelor combinate.

## Concluzii

Integrarea celor trei surse permite identificarea a patru anomalii nedetectate prin analiza individuală. Acestea necesită validare suplimentară pentru stabilirea semnificației hidrologice.
