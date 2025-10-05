#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TTS 辅助背诵工具 - Windows 客户端
功能：鼠标选择文本 + Ctrl触发 -> 朗读按钮 -> 播放音频（支持复读机模式）
"""

import sys
import os
import tempfile
from pathlib import Path
import requests
from PyQt5.QtWidgets import (QApplication, QWidget, QPushButton, QVBoxLayout,
                              QHBoxLayout, QLabel, QComboBox, QCheckBox, QSlider,
                              QSystemTrayIcon, QMenu, QMessageBox)
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QTimer
from PyQt5.QtGui import QIcon, QCursor
from PyQt5.QtMultimedia import QMediaPlayer, QMediaContent
from PyQt5.QtCore import QUrl
import keyboard
import pyperclip

class TTSWorker(QThread):
    """TTS API 请求线程"""
    finished = pyqtSignal(str)  # 音频文件路径
    error = pyqtSignal(str)

    def __init__(self, text, voice, api_url):
        super().__init__()
        self.text = text
        self.voice = voice
        self.api_url = api_url

    def run(self):
        try:
            response = requests.post(
                self.api_url,
                json={"text": self.text, "voice": self.voice},
                timeout=30
            )

            if response.status_code == 200:
                # 保存音频到临时文件
                temp_dir = tempfile.gettempdir()
                audio_path = os.path.join(temp_dir, f"tts_{os.getpid()}.mp3")

                with open(audio_path, 'wb') as f:
                    f.write(response.content)

                self.finished.emit(audio_path)
            else:
                self.error.emit(f"API错误: {response.status_code}")
        except Exception as e:
            self.error.emit(str(e))


class FloatingButton(QWidget):
    """悬浮朗读按钮"""
    def __init__(self, parent=None):
        super().__init__()
        self.parent_window = parent
        self.setWindowFlags(Qt.ToolTip | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground)

        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)

        self.btn = QPushButton("🔊 朗读")
        self.btn.setStyleSheet("""
            QPushButton {
                background-color: #2196F3;
                color: white;
                border: none;
                border-radius: 15px;
                padding: 8px 16px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #1976D2;
            }
            QPushButton:pressed {
                background-color: #0D47A1;
            }
        """)
        self.btn.clicked.connect(self.on_click)
        layout.addWidget(self.btn)
        self.setLayout(layout)

    def on_click(self):
        self.hide()
        if self.parent_window:
            self.parent_window.trigger_tts()


class TTSClient(QWidget):
    """主应用程序"""
    def __init__(self):
        super().__init__()
        self.setWindowTitle("TTS 辅助背诵工具")
        self.setGeometry(100, 100, 400, 300)

        # 配置
        self.api_url = "https://your-worker.workers.dev/"  # 替换为你的 Worker URL
        self.selected_text = ""
        self.current_audio_path = None
        self.repeat_mode = False
        self.infinite_repeat = False  # 持续复读模式
        self.repeat_count = 0
        self.max_repeats = 3

        # 媒体播放器
        self.player = QMediaPlayer()
        self.player.mediaStatusChanged.connect(self.on_media_status_changed)

        # 悬浮按钮
        self.floating_btn = FloatingButton(self)

        # TTS Worker
        self.tts_worker = None

        self.init_ui()
        self.setup_hotkeys()

    def init_ui(self):
        layout = QVBoxLayout()

        # 标题
        title = QLabel("🎤 TTS 辅助背诵工具")
        title.setStyleSheet("font-size: 18px; font-weight: bold; margin: 10px;")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        # 音色选择
        voice_layout = QHBoxLayout()
        voice_layout.addWidget(QLabel("音色:"))
        self.voice_combo = QComboBox()
        self.voice_combo.addItems([
            "ash", "alloy", "echo", "fable", "onyx", "nova",
            "shimmer", "coral", "verse", "ballad", "sage", "amuch", "dan"
        ])
        voice_layout.addWidget(self.voice_combo)
        layout.addLayout(voice_layout)

        # 复读模式
        self.repeat_checkbox = QCheckBox("复读机模式")
        self.repeat_checkbox.stateChanged.connect(self.toggle_repeat_mode)
        layout.addWidget(self.repeat_checkbox)

        # 持续复读选项
        self.infinite_checkbox = QCheckBox("持续复读（无限循环）")
        self.infinite_checkbox.setEnabled(False)
        self.infinite_checkbox.stateChanged.connect(self.toggle_infinite_repeat)
        layout.addWidget(self.infinite_checkbox)

        # 复读次数
        repeat_layout = QHBoxLayout()
        repeat_layout.addWidget(QLabel("复读次数:"))
        self.repeat_slider = QSlider(Qt.Horizontal)
        self.repeat_slider.setMinimum(1)
        self.repeat_slider.setMaximum(10)
        self.repeat_slider.setValue(3)
        self.repeat_slider.setEnabled(False)
        self.repeat_slider.valueChanged.connect(self.update_repeat_count)
        repeat_layout.addWidget(self.repeat_slider)
        self.repeat_label = QLabel("3次")
        repeat_layout.addWidget(self.repeat_label)
        layout.addLayout(repeat_layout)

        # 停止播放按钮
        self.stop_btn = QPushButton("⏹ 停止播放")
        self.stop_btn.setEnabled(False)
        self.stop_btn.clicked.connect(self.stop_playback)
        self.stop_btn.setStyleSheet("""
            QPushButton {
                background-color: #F44336;
                color: white;
                border: none;
                border-radius: 5px;
                padding: 8px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #D32F2F;
            }
            QPushButton:disabled {
                background-color: #CCCCCC;
            }
        """)
        layout.addWidget(self.stop_btn)

        # API 设置
        api_layout = QHBoxLayout()
        api_layout.addWidget(QLabel("API地址:"))
        from PyQt5.QtWidgets import QLineEdit
        self.api_input = QLineEdit(self.api_url)
        self.api_input.textChanged.connect(lambda text: setattr(self, 'api_url', text))
        api_layout.addWidget(self.api_input)
        layout.addLayout(api_layout)

        # 状态显示
        self.status_label = QLabel("状态: 就绪")
        self.status_label.setStyleSheet("color: green; margin: 10px;")
        layout.addWidget(self.status_label)

        # 说明
        info = QLabel(
            "使用方法:\n"
            "1. 鼠标选中文本\n"
            "2. 按住 Ctrl 键\n"
            "3. 点击悬浮朗读按钮\n"
            "或直接按 Ctrl+Shift+S 快捷键"
        )
        info.setStyleSheet("background-color: #E3F2FD; padding: 10px; border-radius: 5px;")
        layout.addWidget(info)

        layout.addStretch()
        self.setLayout(layout)

        # 系统托盘
        self.tray_icon = QSystemTrayIcon(self)
        self.tray_icon.setIcon(self.style().standardIcon(self.style().SP_MediaPlay))

        tray_menu = QMenu()
        show_action = tray_menu.addAction("显示")
        show_action.triggered.connect(self.show)
        quit_action = tray_menu.addAction("退出")
        quit_action.triggered.connect(QApplication.quit)

        self.tray_icon.setContextMenu(tray_menu)
        self.tray_icon.show()

    def setup_hotkeys(self):
        """设置全局热键"""
        # Ctrl 键监听
        keyboard.on_press_key('ctrl', self.on_ctrl_pressed)
        keyboard.on_release_key('ctrl', self.on_ctrl_released)

        # Ctrl+Shift+S 快捷键
        keyboard.add_hotkey('ctrl+shift+s', self.quick_tts)

    def on_ctrl_pressed(self, event):
        """Ctrl 按下时检测选中文本"""
        QTimer.singleShot(100, self.check_selection)

    def on_ctrl_released(self, event):
        """Ctrl 释放时隐藏按钮"""
        self.floating_btn.hide()

    def check_selection(self):
        """检查是否有文本被选中"""
        if keyboard.is_pressed('ctrl'):
            # 模拟 Ctrl+C 复制
            keyboard.send('ctrl+c')
            QTimer.singleShot(50, self.show_floating_button)

    def show_floating_button(self):
        """在鼠标位置显示悬浮按钮"""
        text = pyperclip.paste().strip()
        if text and len(text) > 0:
            self.selected_text = text
            cursor_pos = QCursor.pos()
            self.floating_btn.move(cursor_pos.x() + 10, cursor_pos.y() + 10)
            self.floating_btn.show()

    def quick_tts(self):
        """快捷键触发 TTS"""
        text = pyperclip.paste().strip()
        if text:
            self.selected_text = text
            self.trigger_tts()

    def trigger_tts(self):
        """触发 TTS 生成"""
        if not self.selected_text:
            return

        self.status_label.setText(f"状态: 正在生成音频...")
        self.status_label.setStyleSheet("color: orange;")

        voice = self.voice_combo.currentText()

        self.tts_worker = TTSWorker(self.selected_text, voice, self.api_url)
        self.tts_worker.finished.connect(self.on_tts_finished)
        self.tts_worker.error.connect(self.on_tts_error)
        self.tts_worker.start()

    def on_tts_finished(self, audio_path):
        """TTS 生成完成"""
        self.current_audio_path = audio_path
        self.status_label.setText("状态: 生成成功，正在播放...")
        self.status_label.setStyleSheet("color: green;")
        self.play_audio(audio_path)

    def on_tts_error(self, error_msg):
        """TTS 生成失败"""
        self.status_label.setText(f"状态: 错误 - {error_msg}")
        self.status_label.setStyleSheet("color: red;")
        QMessageBox.warning(self, "错误", f"TTS生成失败:\n{error_msg}")

    def play_audio(self, audio_path):
        """播放音频"""
        self.repeat_count = 0
        url = QUrl.fromLocalFile(audio_path)
        self.player.setMedia(QMediaContent(url))
        self.player.play()
        self.stop_btn.setEnabled(True)

    def on_media_status_changed(self, status):
        """媒体状态变化"""
        if status == QMediaPlayer.EndOfMedia:
            if self.repeat_mode:
                if self.infinite_repeat:
                    # 持续复读模式
                    self.repeat_count += 1
                    self.status_label.setText(f"状态: 持续复读中 (已播放 {self.repeat_count + 1} 次) - 点击停止按钮终止")
                    self.player.play()
                elif self.repeat_count < self.max_repeats - 1:
                    # 固定次数复读
                    self.repeat_count += 1
                    self.status_label.setText(f"状态: 复读中 ({self.repeat_count + 1}/{self.max_repeats})")
                    self.player.play()
                else:
                    # 播放完成
                    self.status_label.setText("状态: 播放完成")
                    self.stop_btn.setEnabled(False)
            else:
                self.status_label.setText("状态: 播放完成")
                self.stop_btn.setEnabled(False)

    def toggle_repeat_mode(self, state):
        """切换复读模式"""
        self.repeat_mode = (state == Qt.Checked)
        self.infinite_checkbox.setEnabled(self.repeat_mode)
        self.repeat_slider.setEnabled(self.repeat_mode and not self.infinite_repeat)

    def toggle_infinite_repeat(self, state):
        """切换持续复读模式"""
        self.infinite_repeat = (state == Qt.Checked)
        self.repeat_slider.setEnabled(self.repeat_mode and not self.infinite_repeat)
        if self.infinite_repeat:
            self.repeat_label.setText("∞ 无限")
        else:
            self.repeat_label.setText(f"{self.max_repeats}次")

    def stop_playback(self):
        """停止播放"""
        self.player.stop()
        self.status_label.setText("状态: 已停止")
        self.status_label.setStyleSheet("color: gray;")
        self.stop_btn.setEnabled(False)

    def update_repeat_count(self, value):
        """更新复读次数"""
        self.max_repeats = value
        self.repeat_label.setText(f"{value}次")

    def closeEvent(self, event):
        """关闭事件"""
        event.ignore()
        self.hide()
        self.tray_icon.showMessage(
            "TTS工具",
            "程序已最小化到系统托盘",
            QSystemTrayIcon.Information,
            2000
        )


def main():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    window = TTSClient()
    window.show()

    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
