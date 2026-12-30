"Starts the COH Opponent Bot."

from classes import oppbot_pages as pages
from classes.oppbot_gui_main_window import GUIMainWindow
from classes.oppbot_logging import enable_logging, start_logging
from classes.oppbot_settings import Settings


def main():
    "Runs the program until its window is closed."
    start_logging()
    settings = Settings()
    enable_logging(settings.data.get('logErrorsToFile'))
    pages.clear_overlay()
    GUIMainWindow(settings).run()


if __name__ == "__main__":
    main()
