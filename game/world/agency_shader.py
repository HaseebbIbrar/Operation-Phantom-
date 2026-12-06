"""Custom multi-light GLSL shader used by every lit object in the game.

Why a custom shader?  Ursina's built-in ``lit_with_shadows_shader`` only reads
ONE light (``p3d_LightSource[1]``), so spotlights and point lights would be
created but contribute nothing to the image.  This shader evaluates:

* ambient light            (sum of all AmbientLights, via p3d_LightModel)
* directional lights       (Lambert diffuse + Blinn-Phong specular + shadow map)
* point lights             (diffuse + specular, distance attenuation)
* spot lights              (as point lights, plus a smooth cone falloff)
* emission                 (screens, signs, lamp bulbs glow regardless of light)
* highlight rim            (Fresnel rim used to highlight interactable objects)
* distance fog             (adds depth to the night-time environments)

All lighting is computed per pixel in view space (Panda3D supplies light
positions/directions already transformed into view space).
"""
from ursina import Vec2, Vec3, Vec4, color, camera
from ursina.shader import Shader

from game.config import MAX_SCENE_LIGHTS

_LIGHT_STRUCT = f"""
uniform struct p3d_LightSourceParameters {{
    vec4 color;
    vec4 position;          // w == 0 -> directional light
    vec3 spotDirection;
    float spotCosCutoff;    // -1 for non-spot lights
    float spotExponent;
    vec3 attenuation;       // constant, linear, quadratic
    sampler2DShadow shadowMap;
    mat4 shadowViewMatrix;
}} p3d_LightSource[{MAX_SCENE_LIGHTS}];
"""

_VERTEX = """#version 150
""" + _LIGHT_STRUCT + """
uniform mat4 p3d_ModelViewProjectionMatrix;
uniform mat4 p3d_ModelViewMatrix;
uniform mat4 p3d_ModelMatrix;
uniform mat3 p3d_NormalMatrix;
uniform vec2 texture_scale;
uniform vec2 texture_offset;

in vec4 vertex;
in vec3 normal;
in vec4 p3d_Color;
in vec2 p3d_MultiTexCoord0;

out vec2 texcoords;
out vec4 vertex_color;
out vec3 view_pos;
out vec3 view_normal;
out vec3 world_pos;
out vec4 shadow_coord[""" + str(MAX_SCENE_LIGHTS) + """];

void main() {
    gl_Position = p3d_ModelViewProjectionMatrix * vertex;
    vec4 vp = p3d_ModelViewMatrix * vertex;
    view_pos = vp.xyz;
    view_normal = normalize(p3d_NormalMatrix * normal);
    world_pos = (p3d_ModelMatrix * vertex).xyz;
    texcoords = p3d_MultiTexCoord0 * texture_scale + texture_offset;
    vertex_color = p3d_Color;
    for (int i = 0; i < p3d_LightSource.length(); ++i) {
        shadow_coord[i] = p3d_LightSource[i].shadowViewMatrix * vp;
    }
}
"""

_FRAGMENT = """#version 150
""" + _LIGHT_STRUCT + """
uniform struct { vec4 ambient; } p3d_LightModel;
uniform sampler2D p3d_Texture0;
uniform vec4 p3d_ColorScale;

uniform vec3 emission;          // added on top, unaffected by lights
uniform float specular_strength;
uniform float shininess;
uniform vec4 highlight_color;   // rgb + strength (a)
uniform vec4 fog_color;         // rgb + amount (a)
uniform float fog_start;
uniform float fog_end;
uniform vec3 camera_world_position;
uniform float shadow_bias;
uniform int receive_shadows;

in vec2 texcoords;
in vec4 vertex_color;
in vec3 view_pos;
in vec3 view_normal;
in vec3 world_pos;
in vec4 shadow_coord[""" + str(MAX_SCENE_LIGHTS) + """];

out vec4 fragment_color;

float sample_shadow(int i) {
    vec4 sc = shadow_coord[i];
    sc.z += shadow_bias * sc.w;
    // 3x3 PCF for soft edges
    float sum = 0.0;
    float texel = 1.0 / 2048.0;
    for (int x = -1; x <= 1; ++x)
        for (int y = -1; y <= 1; ++y)
            sum += textureProj(p3d_LightSource[i].shadowMap, sc + vec4(x * texel * sc.w, y * texel * sc.w, 0.0, 0.0));
    return sum / 9.0;
}

void main() {
    vec4 tex = texture(p3d_Texture0, texcoords);
    vec4 base = tex * p3d_ColorScale * vertex_color;
    vec3 N = normalize(view_normal);
    if (!gl_FrontFacing) N = -N;
    vec3 V = normalize(-view_pos);

    vec3 lit = base.rgb * p3d_LightModel.ambient.rgb;
    vec3 spec_total = vec3(0.0);

    for (int i = 0; i < p3d_LightSource.length(); ++i) {
        vec3 lcol = p3d_LightSource[i].color.rgb;
        if (dot(lcol, lcol) < 1e-6) continue;           // unused slot
        vec4 lp = p3d_LightSource[i].position;
        vec3 L;
        float atten = 1.0;
        if (lp.w == 0.0) {
            L = normalize(lp.xyz);                       // directional
        } else {
            vec3 d = lp.xyz - view_pos;
            float dist = length(d);
            L = d / dist;
            vec3 a = p3d_LightSource[i].attenuation;
            atten = 1.0 / max(a.x + a.y * dist + a.z * dist * dist, 1e-3);
            float cutoff = p3d_LightSource[i].spotCosCutoff;
            if (cutoff > -0.99) {                        // spot cone
                float cosang = dot(-L, normalize(p3d_LightSource[i].spotDirection));
                float edge = smoothstep(cutoff, mix(cutoff, 1.0, 0.35), cosang);
                atten *= edge * pow(max(cosang, 0.0), p3d_LightSource[i].spotExponent);
            }
        }
        float shadow = 1.0;
        // only the directional "sun/moon" light casts shadows: sampling the
        // dummy shadow maps of point/spot lights would waste 9 lookups each
        if (receive_shadows == 1 && lp.w == 0.0) shadow = sample_shadow(i);
        float NdotL = max(dot(N, L), 0.0);
        vec3 H = normalize(L + V);
        float spec = pow(max(dot(N, H), 0.0), shininess) * specular_strength * step(0.0001, NdotL);
        lit += base.rgb * lcol * NdotL * atten * shadow;
        spec_total += lcol * spec * atten * shadow;
    }

    // emission is modulated by the texture, so self-lit screens show their content
    vec3 col = lit + spec_total + emission * tex.rgb;

    // Fresnel rim highlight for selected interactables
    float rim = pow(1.0 - max(dot(N, V), 0.0), 2.0);
    col += highlight_color.rgb * highlight_color.a * (0.35 + rim * 1.4);

    // distance fog
    float d = length(world_pos - camera_world_position);
    float f = clamp((d - fog_start) / max(fog_end - fog_start, 0.001), 0.0, 1.0) * fog_color.a;
    col = mix(col, fog_color.rgb, f);

    fragment_color = vec4(col, base.a);
}
"""

agency_shader = Shader(
    name="agency_shader",
    language=Shader.GLSL,
    vertex=_VERTEX,
    fragment=_FRAGMENT,
    default_input={
        "texture_scale": Vec2(1, 1),
        "texture_offset": Vec2(0, 0),
        "emission": Vec3(0, 0, 0),
        "specular_strength": 0.25,
        "shininess": 32.0,
        "highlight_color": Vec4(0, 0, 0, 0),
        "fog_color": Vec4(0.03, 0.05, 0.08, 0.0),
        "fog_start": 12.0,
        "fog_end": 45.0,
        "shadow_bias": 0.0015,
        "receive_shadows": 1,
    },
)


def update_camera_input():
    """Publish the camera position for fog once per frame on the scene root.

    Every node inherits the input from the root.  (Ursina's ``continuous_input``
    would instead call set_shader_input on *every* entity using the shader each
    frame – hundreds of calls with animated characters – which cost ~4 ms/frame.)
    """
    from ursina import scene
    scene.set_shader_input("camera_world_position", camera.world_position)


def set_atmosphere(fog):
    """Set the fog used by every entity created from now on (rgb, amount, start, end).

    Ursina copies ``default_input`` onto each entity when its shader is
    assigned, so this must run before a level builds its geometry.
    """
    r, g, b, amount, start, end = fog
    agency_shader.default_input["fog_color"] = Vec4(r, g, b, amount)
    agency_shader.default_input["fog_start"] = float(start)
    agency_shader.default_input["fog_end"] = float(end)


# ---------------------------------------------------------------------------
# Shared material states
# ---------------------------------------------------------------------------
# Panda3D can only merge geometry whose render states are *identical*.  Shader
# inputs set separately on each node produce distinct state objects even when
# the values match, which defeats flattenStrong().  We therefore build one
# ShaderAttrib per distinct material and reuse that exact object everywhere.
_material_cache = {}


def material_attrib(spec=0.2, shininess=24.0, emission=(0.0, 0.0, 0.0)):
    from panda3d.core import NodePath, ShaderAttrib
    key = (round(float(spec), 3), round(float(shininess), 1), tuple(round(float(e), 3) for e in emission))
    attrib = _material_cache.get(key)
    if attrib is None:
        if not hasattr(agency_shader, "_shader"):
            agency_shader.compile()
        np = NodePath("material")
        np.setShader(agency_shader._shader)
        np.setShaderInput("specular_strength", key[0])
        np.setShaderInput("shininess", key[1])
        np.setShaderInput("emission", Vec3(*key[2]))
        attrib = np.getAttrib(ShaderAttrib)
        _material_cache[key] = attrib
    return attrib
