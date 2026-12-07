"""Izrezuje Copernicus GLO-30 DEM (© DLR/Airbus, ESA Copernicus, besplatna licenca) za područje Trilja u data/dem.bin (Int16, decimetri) + data/dem.json."""
import json, numpy as np, rasterio
from rasterio.windows import from_bounds
from rasterio.enums import Resampling
W, S, E, N = 16.55, 43.49, 17.0, 43.72
NX = 720                                   # stupci; redovi prema omjeru u metrima
NY = round(NX * (N - S) / ((E - W) * np.cos(np.radians((N + S) / 2))))
url = "https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N43_00_E016_00_DEM/Copernicus_DSM_COG_10_N43_00_E016_00_DEM.tif"
with rasterio.open(url) as ds:
    a = ds.read(1, window=from_bounds(W, S, E, N, ds.transform), out_shape=(NY, NX), resampling=Resampling.bilinear)
a = np.nan_to_num(a, nan=0.0)
(np.round(a * 10).astype('<i2')).tofile('data/dem.bin')
json.dump({"w": W, "s": S, "e": E, "n": N, "nx": NX, "ny": int(NY), "min": float(a.min()), "max": float(a.max()), "scale": 0.1,
           "izvor": "Copernicus DEM GLO-30 © DLR e.V. 2010-2014 i © Airbus Defence and Space GmbH 2014-2018, ESA Copernicus"}, open('data/dem.json', 'w'))
print(NX, NY, a.min(), a.max())
