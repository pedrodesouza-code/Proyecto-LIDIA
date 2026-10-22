"""Inicia/detiene sólo el contenedor y clúster LIDIA ya existentes; nunca los crea."""
import argparse
import io
import json
import shutil
import subprocess
import tarfile

CONTAINER = "proyecto-lidia-ec3-pedro-postgres-1"
VOLUME = "proyecto-lidia-ec3-pedro_lidia_postgres_data"


def docker_command():
    if shutil.which("docker"):
        return ["docker"]
    if shutil.which("flatpak-spawn"):
        return ["flatpak-spawn", "--host", "docker"]
    raise RuntimeError("Docker no está disponible desde esta terminal.")


def call(*args):
    result = subprocess.run(docker_command() + list(args), capture_output=True, timeout=90)
    if result.returncode:
        raise RuntimeError("Docker no pudo ejecutar la operación. Revisá el motor, permisos y contenedor; no se intentó recrearlo.")
    return result.stdout


def inspect_existing():
    container = json.loads(call("inspect", CONTAINER))[0]
    mounts = [m for m in container["Mounts"] if m["Destination"] == "/var/lib/postgresql/data"]
    if len(mounts) != 1 or mounts[0].get("Type") != "volume" or mounts[0].get("Name") != VOLUME:
        raise RuntimeError("El volumen de datos no coincide con el verificado. Se rechaza iniciar el servicio.")
    call("volume", "inspect", VOLUME)
    ports = container["HostConfig"].get("PortBindings", {}).get("5432/tcp") or []
    if not any(p["HostPort"] == "15432" for p in ports):
        raise RuntimeError("El puerto existente no es 15432. Revisalo antes de iniciar.")
    # docker cp sólo lee el archivo; el tar se procesa en memoria.
    data = call("cp", f"{CONTAINER}:/var/lib/postgresql/data/PG_VERSION", "-")
    with tarfile.open(fileobj=io.BytesIO(data)) as archive:
        files = [m for m in archive.getmembers() if m.isfile()]
        if len(files) != 1 or archive.extractfile(files[0]).read().strip() != b"16":
            raise RuntimeError("No se confirmó un clúster PostgreSQL 16 previo. No se iniciará.")
    return container


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["status", "start", "stop"])
    action = parser.parse_args().action
    container = inspect_existing()
    running = container["State"]["Running"]
    print(f"Contenedor: {CONTAINER}; volumen existente: {VOLUME}; clúster: 16; puerto: 15432")
    if action == "start" and not running:
        # Reutiliza ID, imagen, credenciales y volumen. No usa compose up ni initdb.
        call("start", CONTAINER)
        print("Contenedor existente iniciado. Esperá a que su healthcheck indique healthy.")
    elif action == "stop" and running:
        call("stop", "--time", "60", CONTAINER)
        print("Contenedor detenido de forma ordenada. Volumen conservado.")
    else:
        print("Estado:", container["State"]["Status"], container["State"].get("Health", {}).get("Status", "sin healthcheck"))


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, ValueError, KeyError, subprocess.TimeoutExpired, tarfile.TarError) as exc:
        raise SystemExit(str(exc)) from None
