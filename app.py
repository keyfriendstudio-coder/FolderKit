"""FolderKit: crea estructuras de carpetas estandarizadas (100 % offline)."""
import json
import os
import re
import shutil
import sys
from pathlib import Path

APP = "FolderKit"
DATOS = Path(os.environ.get("APPDATA") or Path.home()) / APP
ARCHIVO = DATOS / "plantillas.json"

MAX_NODOS = 2000
MAX_JSON = 5 * 1024 * 1024
RESERVADOS = {"CON", "PRN", "AUX", "NUL",
              *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}
INVALIDOS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')

PLANTILLA_DEFECTO = [{
    "id": "camisas",
    "nombre": "Colección de camisas",
    "prefijo": "CAM01",
    "raiz": "[PREFIJO]_[NOMBRE]",
    "arbol": [
        {"nombre": "01_Diseño", "archivos": [], "hijos": [
            {"nombre": "Fuentes", "archivos": [], "hijos": []},
            {"nombre": "Referencias", "archivos": [], "hijos": []}]},
        {"nombre": "02_Mockups", "archivos": [], "hijos": []},
        {"nombre": "03_Producción", "archivos": [], "hijos": []},
        {"nombre": "04_Entrega_[AÑO]", "archivos": [], "hijos": []},
    ],
}]


def limpiar_nombre(nombre):
    """Convierte un texto en un nombre de carpeta válido en Windows."""
    n = INVALIDOS.sub("_", str(nombre)).strip().rstrip(". ")[:100]
    if not n:
        return "Carpeta"
    if n.split(".")[0].upper() in RESERVADOS:
        n = "_" + n
    return n


def _recurso(nombre):
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base / nombre


def _contar(nodos):
    return sum(1 + _contar(n.get("hijos", [])) for n in nodos if isinstance(n, dict))


class Api:
    """Métodos públicos = accesibles desde JS. Lo privado empieza con '_'."""

    def __init__(self):
        self._ventana = None

    # --- arranque -------------------------------------------------------
    def obtener_ruta_inicial(self):
        """Ruta recibida desde el menú contextual (sys.argv[1]) o ''."""
        if len(sys.argv) < 2:
            return ""
        ruta = sys.argv[1].strip('"')
        if re.fullmatch(r"[A-Za-z]:", ruta):  # "C:\" llega como C:" por las comillas
            ruta += "\\"
        return ruta if os.path.isdir(ruta) else ""

    # --- plantillas -----------------------------------------------------
    def cargar_plantillas(self):
        try:
            if ARCHIVO.stat().st_size > MAX_JSON:
                raise ValueError("archivo demasiado grande")
            datos = json.loads(ARCHIVO.read_text(encoding="utf-8"))
            if isinstance(datos, list) and datos:
                return datos
        except FileNotFoundError:
            pass
        except (OSError, ValueError):
            try:  # conserva el archivo dañado en vez de sobrescribirlo
                os.replace(ARCHIVO, ARCHIVO.with_suffix(".bak"))
            except OSError:
                pass
        return PLANTILLA_DEFECTO

    def guardar_plantillas(self, datos):
        if not isinstance(datos, list):
            return {"ok": False, "error": "Formato inválido"}
        try:
            texto = json.dumps(datos, ensure_ascii=False, indent=1)
            if len(texto) > MAX_JSON:
                return {"ok": False, "error": "Demasiados datos"}
            DATOS.mkdir(parents=True, exist_ok=True)
            tmp = ARCHIVO.with_suffix(".tmp")
            tmp.write_text(texto, encoding="utf-8")
            os.replace(tmp, ARCHIVO)  # escritura atómica
            return {"ok": True}
        except OSError as e:
            return {"ok": False, "error": str(e)}

    # --- diálogos nativos -----------------------------------------------
    def elegir_carpeta(self):
        import webview
        r = self._ventana.create_file_dialog(webview.FileDialog.FOLDER)
        return r[0] if r else ""

    def elegir_archivos(self):
        import webview
        r = self._ventana.create_file_dialog(webview.FileDialog.OPEN, allow_multiple=True)
        return list(r) if r else []

    # --- creación ---------------------------------------------------------
    def crear_estructura(self, destino, nombre_raiz, arbol):
        """Crea <destino>/<nombre_raiz>/<arbol>. Nunca sobrescribe archivos."""
        destino = Path(str(destino))
        if not destino.is_dir():
            return {"ok": False, "error": "La carpeta de destino no existe."}
        if not isinstance(arbol, list) or _contar(arbol) > MAX_NODOS:
            return {"ok": False, "error": "Estructura inválida o demasiado grande."}

        raiz = destino / limpiar_nombre(nombre_raiz)
        faltantes, omitidos = [], []

        def construir(nodos, base):
            for n in nodos:
                if not isinstance(n, dict):
                    continue
                carpeta = base / limpiar_nombre(n.get("nombre", ""))
                carpeta.mkdir(parents=True, exist_ok=True)
                for origen in n.get("archivos", []):
                    o = Path(str(origen))
                    if not o.is_file():
                        faltantes.append(str(o))
                    elif (carpeta / o.name).exists():
                        omitidos.append(o.name)
                    else:
                        shutil.copy2(o, carpeta / o.name)
                construir(n.get("hijos", []), carpeta)

        try:
            raiz.mkdir(exist_ok=True)
            construir(arbol, raiz)
        except OSError as e:
            return {"ok": False, "error": f"No se pudo crear: {e}"}

        try:
            os.startfile(raiz)
        except OSError:
            pass
        return {"ok": True, "ruta": str(raiz), "faltantes": faltantes, "omitidos": omitidos}


def main():
    import webview
    api = Api()
    api._ventana = webview.create_window(
        APP, str(_recurso("index.html")), js_api=api,
        width=980, height=680, min_size=(760, 520))
    webview.start()


if __name__ == "__main__":
    main()
