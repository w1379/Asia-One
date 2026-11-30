"""Configure native Cycles omnidirectional stereo for one rendered eye at a time."""
from math import pi, radians


IPD_KM = 0.000064


def configure(scene, camera, eye):
    """Use one native per-longitude stereo view, writing exactly render.filepath."""
    if eye not in ('left', 'right'):
        raise ValueError(f'Unknown stereo eye {eye!r}')
    if scene.render.engine != 'CYCLES':
        raise ValueError('Omnidirectional stereo requires Cycles')

    data = camera.data
    data.type = 'PANO'
    data.panorama_type = 'EQUIRECTANGULAR'
    data.longitude_min, data.longitude_max = -pi, pi
    data.latitude_min, data.latitude_max = -pi / 2, pi / 2
    data.shift_x = data.shift_y = 0.0
    data.dof.use_dof = False
    data.stereo.use_spherical_stereo = True
    data.stereo.interocular_distance = IPD_KM
    data.stereo.convergence_mode = 'PARALLEL'
    data.stereo.pivot = 'CENTER'
    data.stereo.use_pole_merge = True
    data.stereo.pole_merge_angle_from = radians(60)
    data.stereo.pole_merge_angle_to = radians(80)

    render = scene.render
    render.use_multiview = True
    render.views_format = 'STEREO_3D'
    render.image_settings.views_format = 'INDIVIDUAL'
    for view in render.stereo_views:
        view.use = view.name == eye
        view.file_suffix = ''
    assert [v.name for v in render.stereo_views if v.use] == [eye]
