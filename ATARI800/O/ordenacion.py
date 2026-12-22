import shutil
import unicodedata
from pathlib import Path

# ================= CONFIGURACIÓN =================
BASE_DIR = Path(__file__).resolve().parent
ORIGEN = BASE_DIR
DESTINO = BASE_DIR
LIMITE_POR_CARPETA = 300
DRY_RUN = False  # True = solo simula y muestra cambios; False = mueve los archivos
INCLUIR_OTROS = True  # Si True, símbolos/otros van a "OTROS" con el mismo límite
# =================================================


def normalizar_inicial(nombre: str) -> str:
    """Obtiene la clave de carpeta (A-Z, 0-9 u OTROS) a partir del nombre del archivo."""
    if not nombre:
        return "OTROS"

    # Quita tildes/diacríticos para agrupar p. ej. Á -> A (conserva Ñ si existe)
    base = unicodedata.normalize("NFD", nombre[0])
    sin_acentos = "".join(ch for ch in base if unicodedata.category(ch) != "Mn")
    inicial = (sin_acentos or nombre[0]).upper()

    if "A" <= inicial <= "Z":
        return inicial
    if "0" <= inicial <= "9":
        return "0-9"
    return "OTROS" if INCLUIR_OTROS else "0-9"


def nombre_subcarpeta(grupo: str, indice: int) -> str:
    """Genera nombres tipo C1, C2 o 0-9_1, 0-9_2 para no superar el límite."""
    if grupo == "0-9" or grupo == "OTROS":
        return f"{grupo}_{indice}"
    return f"{grupo}{indice}"


def resolver_destino_unico(carpeta: Path, nombre_archivo: str) -> Path:
    """Evita sobrescribir si ya existe un archivo con el mismo nombre en destino."""
    candidato = carpeta / nombre_archivo
    if not candidato.exists():
        return candidato

    stem = Path(nombre_archivo).stem
    suffix = Path(nombre_archivo).suffix
    contador = 1
    while True:
        candidato = carpeta / f"{stem}_{contador}{suffix}"
        if not candidato.exists():
            return candidato
        contador += 1


def organizar_archivos(
    origen: Path,
    destino: Path,
    limite: int = 300,
    dry_run: bool = True,
) -> None:
    if not origen.exists() or not origen.is_dir():
        raise FileNotFoundError(f"El directorio de origen no existe: {origen}")

    destino.mkdir(parents=True, exist_ok=True)
    destino_resuelto = destino.resolve()

    # Solo archivos en el nivel raíz de ORIGEN (ignora subcarpetas ya creadas)
    archivos = [p for p in origen.iterdir() if p.is_file()]
    archivos.sort(key=lambda p: p.name.lower())

    grupos: dict[str, list[Path]] = {}
    for archivo in archivos:
        clave = normalizar_inicial(archivo.name)
        grupos.setdefault(clave, []).append(archivo)

    total_movidos = 0

    for clave in sorted(grupos.keys()):
        lista = grupos[clave]
        carpeta_grupo = destino / clave

        if len(lista) <= limite:
            planes = [(carpeta_grupo, p) for p in lista]
        else:
            planes = []
            for idx in range(0, len(lista), limite):
                num_bloque = (idx // limite) + 1
                subcarpeta = carpeta_grupo / nombre_subcarpeta(clave, num_bloque)
                for p in lista[idx : idx + limite]:
                    planes.append((subcarpeta, p))

        for carpeta_objetivo, archivo in planes:
            # Evita re-mover archivos que ya están en su carpeta final
            if archivo.parent.resolve() == carpeta_objetivo.resolve():
                continue

            objetivo_final = resolver_destino_unico(carpeta_objetivo, archivo.name)
            if objetivo_final.resolve() == archivo.resolve():
                continue

            if dry_run:
                print(f"[DRY-RUN] {archivo.name}  -->  {objetivo_final}")
            else:
                carpeta_objetivo.mkdir(parents=True, exist_ok=True)
                shutil.move(str(archivo), str(objetivo_final))
            total_movidos += 1

    modo = "simulados" if dry_run else "movidos"
    print(f"\nListo: {total_movidos} archivos {modo}.")


if __name__ == "__main__":
    organizar_archivos(
        origen=ORIGEN,
        destino=DESTINO,
        limite=LIMITE_POR_CARPETA,
        dry_run=DRY_RUN,
    )