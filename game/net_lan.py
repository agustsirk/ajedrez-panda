# -*- coding: utf-8 -*-
"""
Multijugador Wi-Fi LAN para 2 consolas R36 Ultra (Iker vs Papá) sin configurar IPs.
- Autodescubrimiento bidireccional automático (BEACON Broadcast + PROBE activo)
- Fallback de IP directa (por si algún router bloquea broadcast)
- Sincronización autoritativa de ajedrez con secuencia + ACK + reintento automático
  (cero jugadas perdidas o duplicadas aunque el Wi-Fi parpadee)
- Intercambio en vivo de cursor remoto, emotes Panda, relojes, tablas y revancha.
"""

import json
import socket
import time
from typing import Any, Dict, List, Optional, Tuple

from config import DISCOVERY_PORT, GAME_PORT, PROTO_MAGIC


def get_local_ip() -> str:
    """Obtiene la IP LAN real de la R36 Ultra (ej. 192.168.1.42)."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


def get_broadcast_targets(local_ip: str) -> List[str]:
    targets = ["255.255.255.255"]
    parts = local_ip.split(".")
    if len(parts) == 4 and local_ip != "127.0.0.1":
        bcast = f"{parts[0]}.{parts[1]}.{parts[2]}.255"
        if bcast not in targets:
            targets.append(bcast)
    targets.append("127.0.0.1")
    return targets


class PandaLanHost:
    """Servidor UDP autoritativo en la primera R36 Ultra (Host)."""

    def __init__(self, port: int = GAME_PORT, disc_port: int = DISCOVERY_PORT) -> None:
        self.port = port
        self.disc_port = disc_port
        self.local_ip = get_local_ip()
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        self.sock.bind(("0.0.0.0", self.port))
        self.sock.setblocking(False)

        self.client_addr: Optional[Tuple[str, int]] = None
        self.client_last_seen: float = 0.0
        self.client_connected: bool = False
        self.last_client_aid: int = 0
        self.remote_cursor: Optional[Tuple[int, int]] = None
        self.state_seq: int = 0

        self._last_beacon = 0.0
        self._last_heartbeat = 0.0
        self._last_state_payload: Optional[dict] = None
        self._inbox: List[dict] = []

    def _send(self, addr: Tuple[str, int], obj: dict) -> None:
        try:
            raw = json.dumps(obj, separators=(",", ":")).encode("utf-8")
            self.sock.sendto(raw, addr)
        except Exception:
            pass

    def poll(self, room_meta: dict) -> List[dict]:
        """Lee mensajes del cliente, emite beacons si falta rival y devuelve eventos recibidos."""
        now = time.monotonic()
        self._inbox.clear()

        # 1. Emitir BEACON mientras no haya cliente conectado
        if not self.client_connected and (now - self._last_beacon >= 0.45):
            self._last_beacon = now
            beacon = {
                "t": "BEACON",
                "m": PROTO_MAGIC,
                "ip": self.local_ip,
                "port": self.port,
                "host": room_meta.get("host_name", "PAPÁ"),
                "guest": room_meta.get("guest_name", "IKER"),
                "phase": room_meta.get("phase", "LOBBY"),
            }
            raw = json.dumps(beacon, separators=(",", ":")).encode("utf-8")
            for bcast in get_broadcast_targets(self.local_ip):
                try:
                    self.sock.sendto(raw, (bcast, self.disc_port))
                except Exception:
                    pass

        # 2. Leer paquetes entrantes
        while True:
            try:
                raw, addr = self.sock.recvfrom(16384)
            except BlockingIOError:
                break
            except Exception:
                break
            try:
                msg = json.loads(raw.decode("utf-8"))
            except Exception:
                continue

            mtype = msg.get("t")
            if mtype == "PROBE" and msg.get("m") == PROTO_MAGIC:
                if (not self.client_connected) or (addr == self.client_addr):
                    self._send(
                        addr,
                        {
                            "t": "BEACON",
                            "m": PROTO_MAGIC,
                            "ip": self.local_ip,
                            "port": self.port,
                            "host": room_meta.get("host_name", "PAPÁ"),
                            "guest": room_meta.get("guest_name", "IKER"),
                            "phase": room_meta.get("phase", "LOBBY"),
                        },
                    )
                continue

            if mtype == "JOIN":
                if self.client_connected and self.client_addr != addr and (now - self.client_last_seen < 6.0):
                    self._send(addr, {"t": "FULL"})
                    continue
                is_new = (not self.client_connected) or (self.client_addr != addr)
                self.client_addr = addr
                self.client_connected = True
                self.client_last_seen = now
                if is_new:
                    self.last_client_aid = 0
                self._send(addr, {"t": "WELCOME", "m": PROTO_MAGIC})
                if self._last_state_payload is not None:
                    self._send(addr, self._last_state_payload)
                if is_new:
                    self._inbox.append({"t": "CLIENT_JOINED", "ip": addr[0]})
                continue

            if addr != self.client_addr:
                continue

            self.client_last_seen = now
            if mtype == "PING":
                self._send(addr, {"t": "PONG"})
            elif mtype == "CURSOR":
                r, c = msg.get("r"), msg.get("c")
                if isinstance(r, int) and isinstance(c, int) and 0 <= r < 8 and 0 <= c < 8:
                    self.remote_cursor = (r, c)
            elif mtype == "LEAVE":
                self.client_connected = False
                self.client_addr = None
                self.remote_cursor = None
                self._inbox.append({"t": "CLIENT_LEFT"})
            elif mtype == "ACTION":
                aid = int(msg.get("aid", 0))
                self._send(addr, {"t": "ACK", "aid": aid})
                if aid > self.last_client_aid:
                    self.last_client_aid = aid
                    self._inbox.append(msg)

        # 3. Reenviar último estado como heartbeat cada 0.25s para resiliencia Wi-Fi
        if self.client_connected and self.client_addr is not None:
            if now - self.client_last_seen > 8.0:
                self.client_connected = False
                self.remote_cursor = None
                self._inbox.append({"t": "CLIENT_TIMEOUT"})
            elif self._last_state_payload is not None and (now - self._last_heartbeat >= 0.25):
                self._last_heartbeat = now
                self._send(self.client_addr, self._last_state_payload)

        return list(self._inbox)

    def send_state(self, state: dict, bump_seq: bool = True) -> None:
        if bump_seq:
            self.state_seq += 1
        payload = dict(state)
        payload["t"] = "STATE"
        payload["seq"] = self.state_seq
        self._last_state_payload = payload
        self._last_heartbeat = time.monotonic()
        if self.client_connected and self.client_addr is not None:
            self._send(self.client_addr, payload)

    def send_cursor(self, r: int, c: int) -> None:
        if self.client_connected and self.client_addr is not None:
            self._send(self.client_addr, {"t": "CURSOR", "r": r, "c": c})

    def close(self) -> None:
        if self.client_connected and self.client_addr is not None:
            self._send(self.client_addr, {"t": "HOST_CLOSED"})
        try:
            self.sock.close()
        except Exception:
            pass


class PandaLanClient:
    """Cliente UDP para la segunda R36 Ultra: descubre la sala sola y sincroniza de forma confiable."""

    def __init__(self, disc_port: int = DISCOVERY_PORT, game_port: int = GAME_PORT) -> None:
        self.disc_port = disc_port
        self.game_port = game_port
        self.local_ip = get_local_ip()

        self.disc_sock: Optional[socket.socket] = None
        try:
            ds = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            ds.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                ds.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)
            except Exception:
                pass
            ds.bind(("0.0.0.0", self.disc_port))
            ds.setblocking(False)
            self.disc_sock = ds
        except Exception:
            self.disc_sock = None

        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        self.sock.setblocking(False)

        self.host_addr: Optional[Tuple[str, int]] = None
        self.host_info: Dict[str, Any] = {}
        self.connected: bool = False
        self.status_text: str = "BUSCANDO LA OTRA R36 ULTRA EN WIFI..."
        self.remote_cursor: Optional[Tuple[int, int]] = None
        self.last_state_seq: int = -1
        self.latest_state: Optional[dict] = None

        self._next_aid: int = 1
        self._pending_actions: Dict[int, Tuple[dict, float]] = {}
        self._last_probe: float = 0.0
        self._last_join: float = 0.0
        self._last_ping: float = 0.0
        self._last_rx: float = time.monotonic()

    def connect_direct(self, ip: str, port: Optional[int] = None) -> None:
        clean_ip = ip.strip()
        if not clean_ip:
            return
        self.host_addr = (clean_ip, port or self.game_port)
        self.connected = False
        self.status_text = f"CONECTANDO A {clean_ip}..."
        self._send_join()

    def _send(self, obj: dict) -> None:
        if self.host_addr is None:
            return
        try:
            raw = json.dumps(obj, separators=(",", ":")).encode("utf-8")
            self.sock.sendto(raw, self.host_addr)
        except Exception:
            pass

    def _send_join(self) -> None:
        self._send({"t": "JOIN", "m": PROTO_MAGIC})

    def send_action(self, action_kind: str, **kwargs: Any) -> int:
        """Envía una acción confiable (MOVE, EMOTE, DRAW_OFFER, etc.) con reintento hasta ACK."""
        aid = self._next_aid
        self._next_aid += 1
        pkt = {"t": "ACTION", "aid": aid, "k": action_kind}
        pkt.update(kwargs)
        self._pending_actions[aid] = (pkt, time.monotonic())
        self._send(pkt)
        return aid

    def send_cursor(self, r: int, c: int) -> None:
        if self.connected and self.host_addr is not None:
            self._send({"t": "CURSOR", "r": r, "c": c})

    def poll(self) -> Optional[dict]:
        """Procesa descubrimiento, ACK, reintentos y devuelve el último STATE nuevo si llegó."""
        now = time.monotonic()
        new_state: Optional[dict] = None

        # 1. Autodescubrimiento si aún no estamos conectados
        if not self.connected:
            if self.host_addr is None and (now - self._last_probe >= 0.55):
                self._last_probe = now
                probe = json.dumps({"t": "PROBE", "m": PROTO_MAGIC}, separators=(",", ":")).encode("utf-8")
                for bcast in get_broadcast_targets(self.local_ip):
                    try:
                        self.sock.sendto(probe, (bcast, self.game_port))
                    except Exception:
                        pass

            if self.disc_sock is not None:
                while True:
                    try:
                        raw, addr = self.disc_sock.recvfrom(4096)
                    except BlockingIOError:
                        break
                    except Exception:
                        break
                    try:
                        msg = json.loads(raw.decode("utf-8"))
                    except Exception:
                        continue
                    if msg.get("t") == "BEACON" and msg.get("m") == PROTO_MAGIC:
                        hip = addr[0] if addr[0] not in ("0.0.0.0", "") else msg.get("ip", addr[0])
                        hport = int(msg.get("port", self.game_port))
                        self.host_addr = (hip, hport)
                        self.host_info = msg
                        self.status_text = f"SALA ENCONTRADA ({hip}) — ENTRANDO..."

            if self.host_addr is not None and (now - self._last_join >= 0.40):
                self._last_join = now
                self._send_join()

        # 2. Leer paquetes del Host
        while True:
            try:
                raw, addr = self.sock.recvfrom(16384)
            except BlockingIOError:
                break
            except Exception:
                break
            try:
                msg = json.loads(raw.decode("utf-8"))
            except Exception:
                continue

            self._last_rx = now
            mtype = msg.get("t")
            if mtype == "BEACON" and msg.get("m") == PROTO_MAGIC and not self.connected:
                hip = addr[0] if addr[0] not in ("0.0.0.0", "") else msg.get("ip", addr[0])
                hport = int(msg.get("port", self.game_port))
                self.host_addr = (hip, hport)
                self.host_info = msg
                self.status_text = f"SALA ENCONTRADA ({hip}) — ENTRANDO..."
                self._send_join()
            elif mtype == "WELCOME":
                self.connected = True
                if self.host_addr:
                    self.status_text = f"¡CONECTADO A {self.host_addr[0]}!"
            elif mtype == "FULL":
                self.status_text = "SALA LLENA (YA HAY 2 CONSOLAS)"
            elif mtype == "ACK":
                aid = int(msg.get("aid", -1))
                self._pending_actions.pop(aid, None)
            elif mtype == "CURSOR":
                r, c = msg.get("r"), msg.get("c")
                if isinstance(r, int) and isinstance(c, int) and 0 <= r < 8 and 0 <= c < 8:
                    self.remote_cursor = (r, c)
            elif mtype == "HOST_CLOSED":
                self.connected = False
                self.host_addr = None
                self.status_text = "EL ANFITRIÓN CERRÓ LA SALA"
            elif mtype == "STATE":
                self.connected = True
                seq = int(msg.get("seq", 0))
                if seq > self.last_state_seq or self.latest_state is None:
                    self.last_state_seq = seq
                    self.latest_state = msg
                    new_state = msg

        # 3. Reintentar acciones pendientes y enviar ping de vida
        if self.connected:
            for aid, (pkt, sent_at) in list(self._pending_actions.items()):
                if now - sent_at >= 0.20:
                    self._pending_actions[aid] = (pkt, now)
                    self._send(pkt)
            if now - self._last_ping >= 1.5:
                self._last_ping = now
                self._send({"t": "PING"})
            if now - self._last_rx > 8.0:
                self.connected = False
                self.status_text = "SEÑAL WIFI PERDIDA — RECONECTANDO..."

        return new_state

    def close(self) -> None:
        if self.connected and self.host_addr is not None:
            self._send({"t": "LEAVE"})
        for s in (self.sock, self.disc_sock):
            if s is not None:
                try:
                    s.close()
                except Exception:
                    pass
