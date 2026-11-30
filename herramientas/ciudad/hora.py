"""Cambia el nivel abierto entre DÍA y NOCHE (lo usan modo_dia.py y modo_noche.py).

Qué cambia:
  - El parámetro Noche de todos los materiales hechos con M_Base2060 (ventanas y neón se encienden).
  - El sol: de noche queda muy bajito y azulado, como luz de luna, y el cielo se oscurece.
  - La luz del cielo (SkyLight) y la niebla.
  - Un volumen de posprocesado "PP_Hora" (exposición y resplandor del neón).
Si algo queda muy oscuro o muy claro, cambia los números de AJUSTES y vuelve a correrlo.
"""
import unreal

AJUSTES = {
    "dia": {"sol_inclinacion": -45.0, "sol_color": (1.0, 0.96, 0.90), "sol_factor": 1.0,
            "cielo": 1.0, "niebla": 0.02, "exposicion": 0.0, "resplandor": 0.675},
    "noche": {"sol_inclinacion": -25.0, "sol_color": (0.55, 0.65, 1.0), "sol_factor": 0.04,
              "cielo": 0.25, "niebla": 0.05, "exposicion": -1.0, "resplandor": 1.6},
}
CARPETA_MATERIALES = "/Game/Materiales"
ETIQUETA_SOL = "IntensidadDia="


def log(texto):
    unreal.log_warning("[Hora] " + texto)


def cambiar(noche):
    a = AJUSTES["noche" if noche else "dia"]
    eal = unreal.EditorAssetLibrary
    mel = unreal.MaterialEditingLibrary

    # 1. Materiales
    base_ruta = f"{CARPETA_MATERIALES}/M_Base2060"
    cambiados = 0
    if eal.does_asset_exist(base_ruta):
        base = eal.load_asset(base_ruta)
        for ruta in eal.list_assets(CARPETA_MATERIALES, recursive=False, include_folder=False):
            mi = eal.load_asset(ruta)
            if isinstance(mi, unreal.MaterialInstanceConstant) and mi.get_editor_property("parent") == base:
                mel.set_material_instance_scalar_parameter_value(mi, "Noche", 1.0 if noche else 0.0)
                mel.update_material_instance(mi)
                eal.save_loaded_asset(mi)
                cambiados += 1
    else:
        log("No existe M_Base2060: corre primero materiales_2060.py")

    # 2. Luces del nivel
    actores = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    pp = None
    for act in actores.get_all_level_actors():
        if isinstance(act, unreal.DirectionalLight):
            comp = act.get_component_by_class(unreal.DirectionalLightComponent)
            etiquetas = [str(t) for t in act.get_editor_property("tags")]
            guardada = [t for t in etiquetas if t.startswith(ETIQUETA_SOL)]
            if guardada:
                intensidad_dia = float(guardada[0][len(ETIQUETA_SOL):])
            else:  # la primera vez se anota la intensidad original del sol
                intensidad_dia = comp.get_editor_property("intensity")
                act.set_editor_property("tags", act.get_editor_property("tags") + [unreal.Name(f"{ETIQUETA_SOL}{intensidad_dia}")])
            comp.set_intensity(intensidad_dia * a["sol_factor"])
            comp.set_light_color(unreal.LinearColor(*a["sol_color"], 1.0))
            rot = act.get_actor_rotation()
            act.set_actor_rotation(unreal.Rotator(roll=rot.roll, pitch=a["sol_inclinacion"], yaw=rot.yaw), False)
        elif isinstance(act, unreal.SkyLight):
            comp = act.get_component_by_class(unreal.SkyLightComponent)
            comp.set_intensity(a["cielo"])
            comp.recapture_sky()
        elif isinstance(act, unreal.ExponentialHeightFog):
            comp = act.get_component_by_class(unreal.ExponentialHeightFogComponent)
            comp.set_fog_density(a["niebla"])
        elif isinstance(act, unreal.PostProcessVolume) and act.get_actor_label() == "PP_Hora":
            pp = act

    # 3. Posprocesado (exposición y resplandor del neón)
    if pp is None:
        pp = actores.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0))
        pp.set_actor_label("PP_Hora")
        pp.set_editor_property("unbound", True)
    ajustes = pp.get_editor_property("settings")
    ajustes.set_editor_property("override_auto_exposure_bias", True)
    ajustes.set_editor_property("auto_exposure_bias", a["exposicion"])
    ajustes.set_editor_property("override_bloom_intensity", True)
    ajustes.set_editor_property("bloom_intensity", a["resplandor"])
    pp.set_editor_property("settings", ajustes)

    try:
        unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    except Exception:
        pass
    log(f"Modo {'NOCHE' if noche else 'DÍA'} listo ({cambiados} materiales cambiados).")
