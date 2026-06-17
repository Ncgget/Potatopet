import sys
import os
import random
import subprocess
import shutil
from datetime import datetime
from PyQt6.QtWidgets import QApplication, QLabel, QWidget, QVBoxLayout, QMenu, QMessageBox
from PyQt6.QtCore import Qt, QTimer, QPoint
from PyQt6.QtGui import QPixmap, QIcon, QPainter, QAction

if os.name == 'nt':
    import win32gui
    import win32con

# Hilfsfunktion, um Dateien unabhängig vom Arbeitsverzeichnis immer korrekt zu finden
def resource_path(relative_path):
    """ Findet den absoluten Pfad zur Ressource, passend für Entwicklung, 
        PyInstaller-Bundles und Autostart-Ausführung """
    if hasattr(sys, '_MEIPASS'):
        # Wenn es als PyInstaller-EXE läuft (im Onefile-Modus)
        return os.path.join(sys._MEIPASS, relative_path)
    
    # Wenn es normal als Skript läuft oder im AppData-Ordner als extrahierte EXE liegt
    base_path = os.path.dirname(os.path.abspath(sys.argv[0]))
    return os.path.join(base_path, relative_path)

# Umgestellt auf "Potatopet"
def setup_startup(program_name="Potatopet"):
    if os.name != 'nt':
        return
    startup_path = os.path.join(os.environ["USERPROFILE"], "AppData", "Roaming", "Microsoft", "Windows", "Start Menu", "Programs", "Startup")
    shortcut_path = os.path.join(startup_path, f"{program_name}.lnk")
    current_path = os.path.abspath(sys.argv[0])
    install_folder = os.path.join(os.environ["APPDATA"], "PotatoPetData")
    
    if current_path.endswith('.py'):
        target_path = sys.executable
        arguments = f'"{current_path}"'
    else:
        if not os.path.exists(install_folder):
            os.makedirs(install_folder)
        target_exe_path = os.path.join(install_folder, f"{program_name}.exe")
        if current_path != target_exe_path:
            try: 
                shutil.copy2(current_path, target_exe_path)
                
                # Kopiert die Potato-Bilder mit
                src_dir = os.path.dirname(current_path)
                for file_name in ["potato.png", "potato.ico"]:
                    src_file = os.path.join(src_dir, file_name)
                    if os.path.exists(src_file):
                        shutil.copy2(src_file, os.path.join(install_folder, file_name))
            except: 
                pass
        target_path = target_exe_path
        arguments = ""

    if not os.path.exists(shortcut_path):
        try:
            ps_command = (
                f'$WshShell = New-Object -ComObject WScript.Shell; '
                f'$Shortcut = $WshShell.CreateShortcut("{shortcut_path}"); '
                f'$Shortcut.TargetPath = "{target_path}"; '
                f'$Shortcut.Arguments = \'{arguments}\'; '
                f'$Shortcut.WorkingDirectory = "{os.path.dirname(target_path)}"; '
                f'$Shortcut.Save()'
            )
            subprocess.run(["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps_command], check=True, creationflags=subprocess.CREATE_NO_WINDOW)
        except: 
            pass

class PotatoRenderWidget(QWidget):
    def __init__(self, parent, pixmap):
        super().__init__(parent)
        self.pixmap = pixmap
        self.setFixedSize(150, 150)
        self.angle = 0
        self.flip_left = False

    def set_transform(self, angle, flip_left):
        self.angle = angle
        self.flip_left = flip_left
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        center_x = self.width() / 2
        center_y = self.height() / 2
        painter.translate(center_x, center_y)
        if self.flip_left:
            painter.scale(-1, 1)
        if self.angle != 0:
            painter.rotate(self.angle)
        painter.translate(-center_x, -center_y)
        x = (self.width() - self.pixmap.width()) // 2
        y = (self.height() - self.pixmap.height()) // 2
        painter.drawPixmap(x, y, self.pixmap)
        painter.end()

class DesktopPet(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setFixedSize(170, 170)
        self.layout = QVBoxLayout()
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.setLayout(self.layout)
        self.pet_x = 500
        screen_height = QApplication.primaryScreen().geometry().height()
        self.floor_y = screen_height - 60
        self.pet_y = self.floor_y

        # Pfade zu den neuen Potato-Dateien
        image_path = resource_path("potato.png")
        icon_path = resource_path("potato.ico")

        if os.path.exists(icon_path): 
            self.setWindowIcon(QIcon(icon_path))

        if os.path.exists(image_path):
            pix = QPixmap(image_path)
            self.original_pixmap = pix.scaled(110, 110, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        else:
            self.original_pixmap = QPixmap(100, 100)
            self.original_pixmap.fill(Qt.GlobalColor.transparent)

        self.potato_render = PotatoRenderWidget(self, self.original_pixmap)
        self.layout.addWidget(self.potato_render, 0, Qt.AlignmentFlag.AlignCenter)

        self.time_widget = QWidget()
        self.time_widget.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool)
        self.time_widget.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.time_widget.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.time_widget.setFixedSize(140, 42)
        time_layout = QVBoxLayout()
        time_layout.setContentsMargins(0, 0, 0, 0)
        self.time_label = QLabel("")
        self.time_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.time_label.setStyleSheet("""
            QLabel {
                background-color: rgba(255, 255, 255, 0.15);
                color: rgba(255, 255, 255, 0.95);
                font-family: 'Segoe UI', -apple-system, sans-serif;
                font-weight: 600;
                font-size: 13px;
                border: 1px solid rgba(255, 255, 255, 0.25);
                border-radius: 10px;
            }
        """)
        time_layout.addWidget(self.time_label)
        self.time_widget.setLayout(time_layout)
        self.time_widget.hide()

        self.move(int(self.pet_x), int(self.pet_y - self.height()))
        self.drag_position = QPoint()
        self.current_direction = 0
        self.look_left = False
        self.is_jumping = False
        self.jump_speed = 0
        self.gravity = 1
        self.is_spinning = False
        self.current_spin_angle = 0
        
        self.menu_is_open = False

        self.timer_fps = QTimer()
        self.timer_fps.timeout.connect(self.update_60fps_logic)
        self.timer_fps.start(16)

        self.timer_behavior = QTimer()
        self.timer_behavior.timeout.connect(self.choose_new_behavior)
        self.timer_behavior.start(2000)

        self.timer_time_trigger = QTimer()
        self.timer_time_trigger.setSingleShot(True)
        self.timer_time_trigger.timeout.connect(self.announce_time)
        self.restart_time_timer()

        self.timer_time_hide = QTimer()
        self.timer_time_hide.setSingleShot(True)
        self.timer_time_hide.timeout.connect(self.time_widget.hide)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_position = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()
        elif event.button() == Qt.MouseButton.RightButton:
            self.manual_jump(power=-16)
            event.accept()
        elif event.button() == Qt.MouseButton.MiddleButton:
            self.show_context_menu(event.globalPosition().toPoint())
            event.accept()

    def mouseMoveEvent(self, event):
        if self.menu_is_open:
            return
        if event.buttons() == Qt.MouseButton.LeftButton:
            new_pos = event.globalPosition().toPoint() - self.drag_position
            self.move(new_pos)
            self.pet_x = new_pos.x()
            self.floor_y = new_pos.y() + self.height()
            self.pet_y = self.floor_y
            self.position_time_widget()
            event.accept()

    def show_context_menu(self, position):
        self.menu_is_open = True
        
        context_menu = QMenu(self)
        context_menu.setWindowFlags(Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint)
        
        context_menu.setStyleSheet("""
            QMenu {
                background-color: rgb(35, 35, 35);
                color: white;
                border: 1px solid rgb(60, 60, 60);
                border-radius: 6px;
                padding: 4px;
                font-family: 'Segoe UI', sans-serif;
                font-size: 13px;
            }
            QMenu::item {
                padding: 6px 20px;
                background-color: transparent;
            }
            QMenu::item:selected {
                background-color: rgb(70, 70, 70);
            }
        """)
        
        show_time_action = QAction("Show Time", context_menu)
        show_time_action.triggered.connect(self.force_announce_time)
        
        close_menu_action = QAction("Close Menu", context_menu)
        close_menu_action.triggered.connect(context_menu.close)
        
        close_program_action = QAction("Close Program", context_menu)
        close_program_action.triggered.connect(self.close_all)

        delete_pet_action = QAction("Delete Pet", context_menu)
        delete_pet_action.triggered.connect(self.delete_pet_files)
        
        context_menu.addAction(show_time_action)
        context_menu.addAction(close_menu_action)
        context_menu.addAction(close_program_action)
        context_menu.addSeparator()
        context_menu.addAction(delete_pet_action)
        
        context_menu.exec(position)
        self.menu_is_open = False

    def force_announce_time(self):
        self.is_jumping = False
        self.is_spinning = False
        self.announce_time()
        self.manual_jump(power=-18)

    def close_all(self):
        self.time_widget.close()
        self.close()
        sys.exit(0)

    def delete_pet_files(self):
        reply = QMessageBox.question(
            self, 
            "Delete Pet?", 
            "Are you sure you want to completely remove the Desktop Pet and its startup shortcuts?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            program_name = "Potatopet"
            
            if os.name == 'nt':
                startup_path = os.path.join(os.environ["USERPROFILE"], "AppData", "Roaming", "Microsoft", "Windows", "Start Menu", "Programs", "Startup")
                shortcut_path = os.path.join(startup_path, f"{program_name}.lnk")
                if os.path.exists(shortcut_path):
                    try:
                        os.remove(shortcut_path)
                    except:
                        pass
            
            install_folder = os.path.join(os.environ.get("APPDATA", ""), "PotatoPetData")
            if os.path.exists(install_folder):
                try:
                    shutil.rmtree(install_folder, ignore_errors=True)
                except:
                    pass
            
            self.close_all()

    def position_time_widget(self):
        x = self.pet_x + (self.width() - self.time_widget.width()) // 2
        y = self.pet_y - self.height() - self.time_widget.height() + 10
        self.time_widget.move(int(x), int(y))

    def manual_jump(self, power=-16):
        if not self.is_jumping:
            self.jump_speed = power
            self.is_jumping = True

    def restart_time_timer(self):
        random_minutes = random.randint(1, 15)
        self.timer_time_trigger.start(random_minutes * 60 * 1000)

    def announce_time(self):
        if self.is_jumping or self.is_spinning:
            QTimer.singleShot(5000, self.announce_time)
            return
        self.current_direction = 0
        now = datetime.now().strftime("%H:%M")
        self.time_label.setText(f"Hey! It's {now}")
        self.position_time_widget()
        self.time_widget.show()
        
        if os.name == 'nt':
            hwnd_time = int(self.time_widget.winId())
            win32gui.SetWindowPos(hwnd_time, win32con.HWND_TOPMOST, 0, 0, 0, 0, win32con.SWP_NOMOVE | win32con.SWP_NOSIZE | win32con.SWP_NOACTIVATE)

        self.manual_jump(power=-12)
        self.timer_time_hide.start(4000)
        self.restart_time_timer()

    def choose_new_behavior(self):
        if self.menu_is_open or self.is_jumping or self.is_spinning or QApplication.mouseButtons() == Qt.MouseButton.LeftButton:
            return
        actions = ["left", "right", "idle", "spin"]
        choice = random.choice(actions)
        if choice == "left":
            self.current_direction = -2
            self.look_left = True
        elif choice == "right":
            self.current_direction = 2
            self.look_left = False
        elif choice == "idle":
            self.current_direction = 0
        elif choice == "spin":
            self.current_direction = 0
            self.is_spinning = True
            self.current_spin_angle = 0
            self.manual_jump(power=-14)

    def update_60fps_logic(self):
        if self.menu_is_open:
            return

        if QApplication.mouseButtons() == Qt.MouseButton.LeftButton:
            self.potato_render.set_transform(0, self.look_left)
            return
        if self.is_spinning:
            self.current_spin_angle += 12
            if self.current_spin_angle >= 360:
                self.current_spin_angle = 0
                self.is_spinning = False
        if not self.is_jumping and not self.is_spinning:
            self.pet_x += self.current_direction
        screen = QApplication.primaryScreen().geometry()
        if self.pet_x < 0:
            self.pet_x = 0
            self.current_direction = 2
            self.look_left = False
        elif self.pet_x > screen.width() - self.width():
            self.pet_x = screen.width() - self.width()
            self.current_direction = -2
            self.look_left = True
        if self.is_jumping:
            self.pet_y += self.jump_speed
            self.jump_speed += self.gravity
            if self.pet_y >= self.floor_y:
                self.pet_y = self.floor_y
                self.is_jumping = False
                self.current_spin_angle = 0
                self.is_spinning = False
        else:
            self.pet_y = self.floor_y
        self.potato_render.set_transform(self.current_spin_angle, self.look_left)
        self.move(int(self.pet_x), int(self.pet_y - self.height()))
        
        if os.name == 'nt':
            hwnd = int(self.winId())
            win32gui.SetWindowPos(hwnd, win32con.HWND_TOPMOST, 0, 0, 0, 0, win32con.SWP_NOMOVE | win32con.SWP_NOSIZE | win32con.SWP_NOACTIVATE)

        if self.time_widget.isVisible():
            self.position_time_widget()

if __name__ == "__main__":
    setup_startup()
    app = QApplication(sys.argv)
    pet = DesktopPet()
    pet.show()
    
    if os.name == 'nt':
        hwnd = int(pet.winId())
        style = win32gui.GetWindowLong(hwnd, win32con.GWL_EXSTYLE)
        win32gui.SetWindowLong(hwnd, win32con.GWL_EXSTYLE, style | win32con.WS_EX_NOACTIVATE)
        win32gui.SetWindowPos(hwnd, win32con.HWND_TOPMOST, 0, 0, 0, 0, win32con.SWP_NOMOVE | win32con.SWP_NOSIZE | win32con.SWP_SHOWWINDOW)
        
        hwnd_time = int(pet.time_widget.winId())
        style_time = win32gui.GetWindowLong(hwnd_time, win32con.GWL_EXSTYLE)
        win32gui.SetWindowLong(hwnd_time, win32con.GWL_EXSTYLE, style_time | win32con.WS_EX_NOACTIVATE)
        win32gui.SetWindowPos(hwnd_time, win32con.HWND_TOPMOST, 0, 0, 0, 0, win32con.SWP_NOMOVE | win32con.SWP_NOSIZE)

    sys.exit(app.exec())