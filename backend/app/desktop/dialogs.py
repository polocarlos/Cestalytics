"""Mensajes de Windows que no dependen de cómo se muestre Cestalytics."""

import sys

TITLE = "Cestalytics"

# Constantes de la API de Windows.
MB_YESNO = 0x04
MB_ICONERROR = 0x10
MB_ICONWARNING = 0x30
IDYES = 6
SYSTEM_DPI_AWARE = 1


def show_error(message: str) -> None:
    _show_message(message, MB_ICONERROR)


def confirm_closing(window_handle: int) -> bool:
    """Pregunta si cerrar aunque se estén importando tickets."""
    answer = _show_message(
        "Se están importando tickets. Si cierras ahora, faltarán algunos y tendrás que "
        "volver a subirlos.\n\n¿Cerrar de todas formas?",
        MB_YESNO | MB_ICONWARNING,
        window_handle,
    )
    return answer == IDYES


def use_sharp_text() -> None:
    """Sin esto, Windows amplía las ventanas y el texto se ve borroso."""
    if sys.platform == "win32":
        import ctypes

        ctypes.windll.shcore.SetProcessDpiAwareness(SYSTEM_DPI_AWARE)


def _show_message(message: str, style: int, window_handle: int | None = None) -> int:
    if sys.platform != "win32":
        raise NotImplementedError("Estos mensajes solo existen en Windows.")
    import ctypes

    answer: int = ctypes.windll.user32.MessageBoxW(window_handle, message, TITLE, style)
    return answer
