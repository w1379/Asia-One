"""Bake the inhabited cylinder's elongated zero-g cloud bank, in kilometres.

Run with Blender's bundled Python. The two named OpenVDB fields hold extinction
and single-scatter radiance. Light is integrated through the neighbouring cloud
voxels, so overlap and the inner shaded folds survive temporal denoising.
"""
from pathlib import Path
import math
import numpy as np
import openvdb as vdb


ROOT = Path(__file__).resolve().parents[2]
STEP = .010
PATH = ROOT / "media" / "axial_cirrus.vdb"
rng = np.random.default_rng(44017)
noise_table = rng.random((96, 96, 96), dtype=np.float32)


def noise(x, y, z, k, offset):
    x, y, z = (coord * k + off for coord, off in zip((x, y, z), offset))
    ix, iy, iz = (np.floor(coord).astype(np.int32) for coord in (x, y, z))
    fx, fy, fz = (coord - i.astype(np.float32) for coord, i in ((x, ix), (y, iy), (z, iz)))
    fx, fy, fz = (f*f*(3-2*f) for f in (fx, fy, fz))
    value = 0
    for i in (0, 1):
        for j in (0, 1):
            a = noise_table[(ix+i)%96, (iy+j)%96, iz%96]
            b = noise_table[(ix+i)%96, (iy+j)%96, (iz+1)%96]
            value += (a + (b-a)*fz)*(fx if i else 1-fx)*(fy if j else 1-fy)
    return value-.5


def center(x):
    # The near bank enters the upper-left side of the terminal view. Farther
    # in, ventilation slowly winds it around the long, nearly clear axis.
    near = np.exp(-((x-1.8)/2.3)**2)
    return (.33 + .32*np.cos(.42*x+.66) + .16*np.sin(.79*x+.2) + .67*near,
            .24 + .37*np.sin(.38*x+.52) + .13*np.cos(.71*x) + .46*near)


def make_cloud_heads():
    heads = []
    for x in np.arange(.48, 45.05, .27):
        x += rng.uniform(-.10, .10)
        y,z = center(x)
        swell = .76+.23*math.sin(x*1.62)+.19*math.sin(.65*x+.43)
        for j in range(3):
            px = x + rng.uniform(-.23, .23)
            py = y + rng.uniform(-.15, .18)
            pz = z + rng.uniform(-.105, .11)
            r = rng.uniform(.095,.26)*swell
            heads.append((px,py,pz, r*rng.uniform(1.5,2.65), r*rng.uniform(.85,1.3), r))
        # A discontinuous flanking streamer detaches and rejoins the bank.
        if math.sin(x*1.45+.4) > -.54:
            heads.append((x,y-.23-.13*math.sin(1.17*x),z-.14+.11*math.cos(.93*x),
                          .45,.10,.064+rng.uniform(.0,.058)))
    return heads


def bake():
    grids = [vdb.FloatGrid() for _ in range(2)]
    for grid,name in zip(grids,('density','inscatter')):
        grid.name = name
        grid.gridClass = vdb.GridClass.FOG_VOLUME
        grid.transform = vdb.createLinearTransform(voxelSize=STEP)
    heads = make_cloud_heads()
    for start in range(15, int(45/STEP), 36):
        stop = min(start+36, int(45/STEP))
        local = [h for h in heads if start*STEP-h[0] < h[3]+.24 and h[0]-stop*STEP < h[3]+.24]
        if not local:
            continue
        y0,z0 = [math.floor(min(h[axis]-h[axis+3] for h in local)/STEP)-25 for axis in (1,2)]
        y1,z1 = [math.ceil(max(h[axis]+h[axis+3] for h in local)/STEP)+26 for axis in (1,2)]
        x,y,z = (v.astype(np.float32)*STEP for v in np.ogrid[start:stop,y0:y1,z0:z1])
        # Turn a shear layer over on itself before sampling small-scale erosion.
        ny = noise(x*.78,y,z,2.4,(5,39,2))
        nz = noise(x*.72,y,z,2.8,(52,11,12))
        qy = y+ny*.171+.052*np.sin(15*z+2.1*x+3.4*nz)
        qz = z+nz*.164+.046*np.cos(14*y-1.2*x+3.2*ny)
        base = np.full((stop-start,y1-y0,z1-z0),-.95,dtype=np.float32)
        for px,py,pz,rx,ry,rz in local:
            d = (1 - np.sqrt(((x-px)/rx)**2+((qy-py)/ry)**2+((qz-pz)/rz)**2))*min(ry,rz)
            blend = np.maximum(.035-np.abs(base-d),0)
            base = np.maximum(base,d) + blend*blend/(4*.035)
        medium = noise(x,qy,qz,6.3,(2,3,52))
        fine = noise(x+medium*.031,qy,qz,15.5,(81,21,4))
        fine2 = noise(x,qy+fine*.018,qz,33,(3,5,19))
        # A low-density veil connects individual rising heads, while their
        # outer edges retain wisps, apertures and broken smaller billows.
        density = np.clip((base + .21*medium+.112*fine+.053*fine2+.012)*13,0,1.55)
        density = density**1.15
        cy,cz = center(x)
        radius = np.sqrt((y-cy)**2/.50**2+(z-cz+.045)**2/.24**2)
        veil = np.clip((1-radius)*.45 + .78*medium+.32*fine, 0,.36)
        density += veil*veil
        # Wind-sheared sheets climb out from each condensation bank. Thin
        # folds and their long broken leading edges give a continuous vapour
        # axis when viewed end-on, while leaving apertures around each sun.
        rel_y=y-cy
        fold=.095*np.sin(3.5*x+4.9*rel_y)+.055*np.sin(.97*x-8.3*rel_y)
        mid=cz+.13+fold+.09*ny
        dy=(rel_y+.20+.05*np.sin(x*.85))/.37
        spread=np.maximum(0,1-dy*dy)
        distance=np.abs(z-mid-.10*rel_y-.055*medium)
        sheet=np.clip((.072-distance+.036*fine)*12,0,1)
        streak=noise(x*.24,y*.91,z*1.22,12.8,(24,11,45))
        stream=np.clip(.55+.95*streak+.7*medium,0,1)
        density+=.56*spread*sheet*stream
        # A more persistent outer cirrus layer is drawn along the shear, with
        # transverse wisps separated by grooves. This survives an oblique view
        # between the broken pearl-like tops without making an opaque tube.
        wing=(y-cy-.18)/.36
        fold_z=cz-.08+wing*.13+.053*np.sin(2.14*x+wing*3.9)
        contour=(z-fold_z)/(.065+.03*(.5+.5*np.cos(2.7*x)))
        fibre=np.clip(.50+1.15*noise(x*.18,y,z,21.,(32,19,40))+.42*medium,0,1)
        density+=.42*np.exp(-wing**2-contour**2)*fibre
        fade = np.clip((x-.25)/1.35,0,1)*np.clip((45.-x)/.65,0,1)
        fade *= (.70+.30*(.5+.5*np.cos(2.9*x+1.4*np.sin(x*.7))))
        r = np.sqrt(y*y+z*z)
        # Fusion heating keeps a clear eye inside the axial cloud. A broad
        # radial falloff reveals the silver discs against deep space in the
        # cloud on the northern sightline, as well as from the waterfront.
        v=np.clip((r-.205)/.32,0,1)
        inner=.012+.988*v*v*(3-2*v)
        density *= fade*inner
        density[density < .009] = 0.
        # Integrate optical depth toward two large areas of reflected light.
        # Every tile retains at least 190 m of padding along its y and z axes.
        tau_key = np.zeros_like(density)
        for step, width in ((2,3),(5,4),(9,5),(14,6),(21,9),(31,11),(44,15)):
            sample = np.roll(density,(-int(step*.60),-step),(1,2))
            sample[:,-int(step*.60):,:]=0
            sample[:,:,-step:]=0
            tau_key += sample * (width*STEP*9.1)
        scatter = .16 + 1.68*np.exp(-tau_key) + .17*np.exp(-.38*tau_key)
        irradiance = density * scatter * (1 + .40*fine)
        for grid,value in zip(grids,(density,irradiance)):
            grid.copyFromArray(np.ascontiguousarray(value, dtype=np.float32),ijk=(start,y0,z0))
        if (start-15)%720==0:
            print('Condensate',round(start*STEP,1),'km',flush=True)
    for grid in grids:
        grid.prune()
    vdb.write(str(PATH),grids=grids)
    print(PATH,[g.activeVoxelCount() for g in grids],flush=True)


if __name__=='__main__':
    bake()
