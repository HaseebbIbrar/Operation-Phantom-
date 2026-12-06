"""Third-person orbit camera.

Hierarchy:  CameraRig (pivot, follows player)  ->  camera (offset backwards)

* Mouse rotates the pivot (yaw / pitch, pitch clamped).
* Mouse wheel changes the target distance (zoom), smoothed.
* Each frame a ray is cast from the pivot towards the desired camera spot;
  if a wall is in the way the camera is pulled in front of it, so it never
  clips through geometry.
* ``focus()`` temporarily frames a point (used for dialogue close-ups and the
  ending sequence); ``release()`` returns control.
"""
import math

from ursina import Entity, Vec3, camera, mouse, time, lerp, held_keys

from game import config


def _lerp_angle(a, b, t):
    diff = (b - a + 180) % 360 - 180
    return a + diff * t


class CameraRig(Entity):
    def __init__(self, target, collision, settings=None, **kwargs):
        super().__init__(**kwargs)
        self.target = target
        self.collision = collision
        self.settings = settings
        self.yaw = target.rotation_y if target else 0
        self.pitch = 15.0
        self.target_distance = config.CAMERA_DEFAULT_DIST
        self.distance = self.target_distance
        self.shoulder = 0.35
        self.control_enabled = False
        self._focus = None            # dict with position/yaw/pitch/distance
        self.follow_speed = 12.0
        self.suspended = False        # True while another view (inspector) owns the camera
        self._was_active = False
        self._settle = 0
        camera.parent = self
        camera.position = (0, 0, -self.distance)
        camera.rotation = (0, 0, 0)
        camera.fov = 68
        camera.clip_plane_near = 0.05
        if self.target:
            self.position = self.target.world_position + Vec3(0, config.CAMERA_HEIGHT, 0)

    # ------------------------------------------------------------------
    @property
    def sensitivity(self):
        return self.settings.mouse_sensitivity if self.settings else 1.0

    @property
    def invert_y(self):
        return self.settings.invert_y if self.settings else False

    def focus(self, position, yaw, pitch=8, distance=2.6, shoulder=0.0):
        self._focus = dict(position=Vec3(*position), yaw=yaw, pitch=pitch, distance=distance, shoulder=shoulder)

    def release(self):
        self._focus = None

    def snap_behind_target(self):
        self.yaw = self.target.rotation_y
        self.position = self.target.world_position + Vec3(0, config.CAMERA_HEIGHT, 0)

    def input(self, key):
        if not self.control_enabled or self._focus:
            return
        if key == "scroll up":
            self.target_distance = max(config.CAMERA_MIN_DIST, self.target_distance - 0.6)
        elif key == "scroll down":
            self.target_distance = min(config.CAMERA_MAX_DIST, self.target_distance + 0.6)

    # ------------------------------------------------------------------
    def update(self):
        if self.suspended:
            return
        dt = min(time.dt, 0.05)
        if self._focus:
            f = self._focus
            k = min(1, dt * 3.5)
            self.position = lerp(self.position, f["position"], k)
            self.yaw = _lerp_angle(self.yaw, f["yaw"], k)
            self.pitch = lerp(self.pitch, f["pitch"], k)
            want_dist = f["distance"]
            shoulder = f["shoulder"]
        else:
            active = self.control_enabled and mouse.locked
            if active and not self._was_active:
                self._settle = 3              # the first frames after locking the cursor carry a re-centring jump
            self._was_active = active
            if active:
                vx, vy = mouse.velocity[0], mouse.velocity[1]
                if self._settle > 0:
                    self._settle -= 1
                elif abs(vx) < 0.2 and abs(vy) < 0.2:   # ignore impossible single-frame jumps
                    sens = 160 * self.sensitivity
                    self.yaw += vx * sens
                    dy = vy * sens
                    self.pitch += dy if self.invert_y else -dy
                # keyboard fallback for orbit (arrow keys) – accessibility
                self.yaw += (held_keys["right arrow"] - held_keys["left arrow"]) * 90 * dt
                self.pitch += (held_keys["down arrow"] - held_keys["up arrow"]) * 60 * dt
            self.pitch = max(config.CAMERA_PITCH_MIN, min(config.CAMERA_PITCH_MAX, self.pitch))
            if self.target:
                goal = self.target.world_position + Vec3(0, config.CAMERA_HEIGHT, 0)
                self.position = lerp(self.position, goal, min(1, dt * self.follow_speed))
            want_dist = self.target_distance
            shoulder = self.shoulder

        self.rotation = Vec3(self.pitch, self.yaw, 0)

        # --- shoulder offset, blocked by walls on the side ---
        right = self.right
        side_hit = self.collision.raycast(tuple(self.world_position), tuple(right), shoulder + 0.25, camera_only=True)
        if side_hit is not None:
            shoulder = max(0.0, side_hit - 0.25)

        # --- collision: pull camera in front of walls ---
        origin = self.world_position + right * shoulder
        back = -self.forward
        hit = self.collision.raycast(tuple(origin), tuple(back), want_dist + 0.3, camera_only=True)
        allowed = want_dist if hit is None else max(0.35, hit - 0.3)
        if allowed < self.distance:
            self.distance = lerp(self.distance, allowed, min(1, dt * 25))   # pull in fast
        else:
            self.distance = lerp(self.distance, allowed, min(1, dt * 4))    # ease back out
        camera.position = Vec3(shoulder, 0, -self.distance)

        # hide the player model when the camera is inside its head
        if self.target is not None and hasattr(self.target, "model_root"):
            self.target.model_root.visible = self.distance > 0.85 or bool(self._focus)
