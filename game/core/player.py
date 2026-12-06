"""Third-person player controller (Agent WREN).

Movement is relative to the camera's yaw: W always walks "into the screen".
Velocity is smoothed (acceleration/deceleration), collisions are resolved
against the level's AABB world, and the body turns smoothly towards the
direction of travel.  The procedural Humanoid supplies the walk animation.
"""
import math

from ursina import Entity, Vec3, held_keys, lerp

from game import config
from game.core import clock
from game.world.characters import Humanoid, Outfit

PLAYER_OUTFIT = Outfit(jacket=(74, 82, 98), trousers=(46, 50, 60), shirt=(70, 78, 92),
                       tie=(70, 78, 92), skin=(204, 162, 134), hair=(40, 30, 24),
                       has_tie=False, coat=True, hair_style="short")


class Player(Entity):
    def __init__(self, collision, rig_getter, **kwargs):
        super().__init__(**kwargs)
        self.collision = collision
        self.rig_getter = rig_getter
        self.model_root = Humanoid(PLAYER_OUTFIT, parent=self)
        self.velocity = Vec3(0, 0, 0)
        self.control_enabled = False
        self.speed = 0.0
        self.distance_walked = 0.0

    def teleport(self, position, yaw=0):
        self.position = Vec3(*position)
        self.rotation_y = yaw
        self.velocity = Vec3(0, 0, 0)

    def face(self, point):
        d = Vec3(*point) - self.world_position
        if d.x or d.z:
            self.rotation_y = math.degrees(math.atan2(d.x, d.z))

    def update(self):
        dt = min(clock.world_dt(), 0.1)
        if dt <= 0:
            return
        k = config.KEYS
        wish = Vec3(0, 0, 0)
        running = False
        if self.control_enabled:
            fwd = held_keys[k["forward"]] - held_keys[k["back"]]
            side = held_keys[k["right"]] - held_keys[k["left"]]
            rig = self.rig_getter()
            yaw = math.radians(rig.yaw if rig else self.rotation_y)
            f = Vec3(math.sin(yaw), 0, math.cos(yaw))
            r = Vec3(math.cos(yaw), 0, -math.sin(yaw))
            wish = f * fwd + r * side
            if wish.length() > 1:
                wish = wish.normalized()
            running = bool(held_keys[k["sprint"]])

        max_speed = config.PLAYER_RUN_SPEED if running else config.PLAYER_WALK_SPEED
        target_vel = wish * max_speed
        accel = 10.0 if wish.length() > 0 else 12.0
        self.velocity = lerp(self.velocity, target_vel, min(1, dt * accel))

        # Sub-stepped movement: never advance more than 0.12 m per collision
        # check, so a frame-time spike can't tunnel the player through a wall.
        step_dx = self.velocity.x * dt
        step_dz = self.velocity.z * dt
        steps = max(1, int(math.ceil(math.hypot(step_dx, step_dz) / 0.12)))
        x, z = self.x, self.z
        for _ in range(steps):
            x, z = self.collision.resolve_circle(x + step_dx / steps, z + step_dz / steps,
                                                 config.PLAYER_RADIUS, 0.05, config.PLAYER_HEIGHT)
        moved = math.hypot(x - self.x, z - self.z)
        self.distance_walked += moved
        # remove the velocity component that pushes into an obstacle
        if moved < math.hypot(step_dx, step_dz) * 0.5:
            self.velocity *= 0.5
        self.x, self.z = x, z
        self.speed = moved / dt

        # turn towards movement direction (smooth rotation)
        if self.velocity.length() > 0.3:
            target_yaw = math.degrees(math.atan2(self.velocity.x, self.velocity.z))
            diff = (target_yaw - self.rotation_y + 180) % 360 - 180
            self.rotation_y += diff * min(1, dt * config.PLAYER_TURN_SPEED)

        self.model_root.animate(dt, self.speed / config.PLAYER_WALK_SPEED)
