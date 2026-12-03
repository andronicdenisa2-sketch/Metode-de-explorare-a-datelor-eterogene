
# CP4_U7 – Structuri și anomalii

## Obiectiv

Identificarea clusterelor și anomaliilor în datele privind evoluția suprafeței lacurilor Amara, Nuntași și Techirghiol, în perioada 2015–2021.

## Date utilizate

- JRC Global Surface Water – suprafața lacurilor;
- ERA5-Land – temperatură și precipitații;
- MODIS – temperatura suprafeței zi/noapte;
- 139 observații × 5 trăsături;
- Split temporal: 99 train / 40 test.

## Metode aplicate

- PCA și K-means pentru identificarea structurilor;
- Isolation Forest pentru detectarea anomaliilor;
- Bootstrap (100 de rulări) pentru evaluarea stabilității;
- Analiză de ablație pentru evaluarea contribuției fiecărei surse.

## Rezultate principale

- Datele combinate: 82,34% varianță explicată prin PCA și Silhouette Score de 0,4763.
- Identificarea a 4 anomalii exclusive datelor combinate.
- Stabilitate bootstrap pe test: ARI = 0,8913 și Jaccard = 0,7997 pentru datele combinate.
- MODIS influențează cel mai mult structura clusterelor, iar ERA5-Land selecția anomaliilor, conform analizei de ablație.
- Anomalia Techirghiol – august 2020 își păstrează caracterul exclusiv în 66% dintre rulările bootstrap.

## Concluzii

Integrarea surselor evidențiază anomalii multivariate care nu sunt identificate prin analiza individuală. Acestea necesită interpretare suplimentară pentru validarea semnificației hidrologice.

