"""Synthesize the axial condensate as an editable sparse density grid (km)."""
from pathlib import Path
import numpy as np
import openvdb as vdb

BASE = Path(__file__).resolve().parent.parent
OUT = BASE / "media" / "axial_condensate.vdb"
VOXEL = .019
rng = np.random.default_rng(199411)
lattice = rng.random((101, 101, 101), dtype=np.float32)


def field(x, y, z, scale, shift):
    axes = [v * scale + s for v, s in zip((x, y, z), shift)]
    cells = [np.floor(v).astype(np.int32) for v in axes]
    f = [v - i for v, i in zip(axes, cells)]
    f = [a * a * (3 - 2 * a) for a in f]
    out = 0
    for i in range(2):
        for j in range(2):
            for k in range(2):
                value = lattice[(cells[0] + i) % 101, (cells[1] + j) % 101, (cells[2] + k) % 101]
                out = out + value * (f[0] if i else 1-f[0]) * (f[1] if j else 1-f[1]) * (f[2] if k else 1-f[2])
    return out


def main():
    grid = vdb.FloatGrid()
    grid.name = "density"
    grid.gridClass = vdb.GridClass.FOG_VOLUME
    grid.transform = vdb.createLinearTransform(voxelSize=VOXEL)
    light = vdb.FloatGrid()
    light.name = "inscatter"
    light.transform = grid.transform
    # An evacuated pocket at the observation terminal opens onto braids of condensate.
    # A clear, narrow central channel lets the first silver photosphere remain visible.
    for i in range(8, int(44.9 / VOXEL), 40):
        x, y, z = np.ogrid[i:i+40, -67:68, -69:70]
        x, y, z = [v.astype(np.float32) * VOXEL for v in (x,y,z)]
        phase = x*.91+.49*np.sin(x*1.27)
        cy = .29*np.cos(phase)+.10*np.sin(x*1.63)
        cz = .30*np.sin(phase)+.11*np.cos(x*.78)
        if i < 250:
            cy = cy+.72*np.exp(-((x-2.0)/1.75)**2)
            cz = cz+.46*np.exp(-((x-2.0)/1.75)**2)
        dist = np.sqrt(((y-cy)/1.05)**2 + ((z-cz)/.87)**2)
        branch = np.sqrt(((y+.31*np.cos(phase+.38))/.81)**2 + ((z+.31*np.sin(phase+.55))/.75)**2)
        n0 = field(x,y,z,1.57,(20,14,2))
        n1 = field(x+ .19*n0,y-.18*n0,z,4.7,(9,42,27))
        n2 = field(x,y+.11*n1,z,12.4,(37,10,15))
        n3 = field(x,y,z,28.5,(8,31,2))
        billow = (n0-.5)*.83+(n1-.5)*.44+(n2-.5)*.20+(n3-.5)*.085
        width = .205+.07*np.sin(x*1.12)+.055*np.cos(x*3.1)
        body = np.maximum(width-dist, .075+.055*np.sin(x*.85)-branch)+billow*.78
        ribbon_y = .31*np.sin(.31*x+.7)+.09*np.sin(.74*x)
        ribbon_z = .22+.14*np.cos(.45*x)-.055*np.cos(1.17*x)
        fine = field(x*.34,y*1.3,z,9.2,(4,22,6))-.5
        ribbon = .148-np.sqrt(((y-ribbon_y)/1.28)**2+((z-ribbon_z)/.85)**2)
        ribbon = ribbon + .085*fine + .075*(n1-.5)
        body = np.maximum(body, ribbon)
        fade = np.clip((x-.28)/2.6,0,1)*np.clip((45-x)/1.0,0,1)
        channel = .015 + .985*np.clip((np.sqrt(y*y+z*z)-.11)/.22,0,1)
        density = np.clip(body*4.0,0,1.3)**1.4*fade*channel
        density[density<.005] = 0.
        grid.copyFromArray(density.astype(np.float32),ijk=(i,-67,-69))
        # Optical depth along an oblique key direction gives the humid interior
        # a cool core, with bright scalloped edges in the breaking condensate.
        optical = sum(np.roll(density,(-s,-s//2),(1,2)) for s in (2,4,7,11,17))
        lit = .06+.95*np.exp(-optical*.98)
        wisp=np.clip(ribbon*5.,0,1)**1.28 * fade * channel
        energy = density * (lit+.10*n2) + wisp * (.49+.45*n1) * (.53+1.0*n2)
        light.copyFromArray(energy.astype(np.float32),ijk=(i,-67,-69))
    grid.prune()
    light.prune()
    vdb.write(str(OUT), grids=[grid, light])
    print(OUT, grid.activeVoxelCount(), flush=True)


if __name__ == "__main__":
    main()
