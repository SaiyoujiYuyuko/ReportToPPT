"""PyQt6 GUI application for ReportToPPT."""

from __future__ import annotations

import pathlib
import traceback

from PyQt6 import QtCore, QtWidgets

from ..config import MissingSettingError, load_settings
from ..pipeline import ReportToPPTPipeline
from ..pipeline_steps import default_steps


class WorkerSignals(QtCore.QObject):
    finished = QtCore.pyqtSignal(object)
    failed = QtCore.pyqtSignal(str)


class PipelineWorker(QtCore.QRunnable):
    def __init__(self, report_path: pathlib.Path, style_hint: str) -> None:
        super().__init__()
        self.report_path = report_path
        self.style_hint = style_hint
        self.signals = WorkerSignals()

    @QtCore.pyqtSlot()
    def run(self) -> None:
        try:
            settings = load_settings()
            steps = tuple(default_steps(style_hint=self.style_hint))
            pipeline = ReportToPPTPipeline(settings=settings, steps=steps)
            context = pipeline.run(self.report_path)
            self.signals.finished.emit(context)
        except Exception as exc:  # pragma: no cover - GUI integration
            traceback_str = "".join(traceback.format_exception(exc))
            self.signals.failed.emit(traceback_str)


class MainWindow(QtWidgets.QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("ReportToPPT")
        self.setMinimumSize(600, 400)

        self.report_path_edit = QtWidgets.QLineEdit(readOnly=True)
        browse_button = QtWidgets.QPushButton("选择报告")
        browse_button.clicked.connect(self._on_browse)

        style_label = QtWidgets.QLabel("PPT 风格提示：")
        self.style_input = QtWidgets.QLineEdit()
        self.style_input.setPlaceholderText("例如：科技蓝色调，极简风")

        self.run_button = QtWidgets.QPushButton("开始处理")
        self.run_button.clicked.connect(self._on_run)

        self.log_output = QtWidgets.QPlainTextEdit(readOnly=True)

        path_layout = QtWidgets.QHBoxLayout()
        path_layout.addWidget(self.report_path_edit)
        path_layout.addWidget(browse_button)

        form_layout = QtWidgets.QFormLayout()
        form_layout.addRow("报告路径：", path_layout)
        form_layout.addRow(style_label, self.style_input)

        layout = QtWidgets.QVBoxLayout(self)
        layout.addLayout(form_layout)
        layout.addWidget(self.run_button)
        layout.addWidget(QtWidgets.QLabel("运行日志："))
        layout.addWidget(self.log_output)

        self.thread_pool = QtCore.QThreadPool.globalInstance()

    def _on_browse(self) -> None:
        file_dialog = QtWidgets.QFileDialog(self)
        file_dialog.setNameFilters([
            "文本文件 (*.txt)",
            "所有文件 (*.*)",
        ])
        if file_dialog.exec() == QtWidgets.QDialog.DialogCode.Accepted:
            filenames = file_dialog.selectedFiles()
            if filenames:
                self.report_path_edit.setText(filenames[0])

    def _on_run(self) -> None:
        if self.thread_pool.activeThreadCount() > 0:
            self._append_log("正在运行，请稍候...")
            return

        path_text = self.report_path_edit.text().strip()
        if not path_text:
            self._append_log("请先选择报告文件。")
            return

        report_path = pathlib.Path(path_text)
        if not report_path.exists():
            self._append_log("报告文件不存在。")
            return

        style_hint = self.style_input.text().strip() or "现代科技风格"

        worker = PipelineWorker(report_path, style_hint)
        worker.signals.finished.connect(self._on_finished)
        worker.signals.failed.connect(self._on_failed)
        self.run_button.setEnabled(False)
        self._append_log("开始处理...")
        self.thread_pool.start(worker)

    def _on_finished(self, context) -> None:  # noqa: ANN001 - Qt signal signature
        self.run_button.setEnabled(True)
        self._append_log("处理完成，生成结果如下：")
        if context.directory_outline:
            self._append_log("目录：" + context.directory_outline[:500])
        if context.ppt_outline:
            self._append_log("PPT 大纲：" + context.ppt_outline[:500])
        if context.ppt_design:
            self._append_log("设计方案：" + context.ppt_design[:500])

    def _on_failed(self, message: str) -> None:
        self.run_button.setEnabled(True)
        self._append_log("处理失败：")
        self._append_log(message)

    def _append_log(self, text: str) -> None:
        self.log_output.appendPlainText(text)


def main() -> int:
    import sys

    app = QtWidgets.QApplication(sys.argv)

    try:
        load_settings()
    except MissingSettingError as exc:
        QtWidgets.QMessageBox.critical(None, "配置错误", str(exc))
        return 1

    window = MainWindow()
    window.show()
    return app.exec()
