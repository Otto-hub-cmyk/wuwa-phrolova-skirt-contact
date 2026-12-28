"""Two dialogs. Never write to the input folder or edit the active wardrobe."""
from pathlib import Path
import sys
from tkinter import Tk, filedialog, messagebox
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import build

def main():
    window = Tk()
    window.withdraw()
    try:
        src = filedialog.askdirectory(parent=window, mustexist=True,
            title='1 / 2   选择原版白裙 v2 的导入目录（含 mer.glb）')
        if not src:
            return
        print('正在核对原版和补丁。Checking files…', flush=True)
        build.check_input(Path(src).resolve())
        dest = filedialog.askdirectory(parent=window, mustexist=True,
            title='2 / 2   选择存放新副本的上级文件夹（建议在衣柜外）')
        if not dest:
            return
        target = Path(dest) / build.TITLE
        if not messagebox.askokcancel('素弦 · H7',
            f'将在以下位置新建一套服装，原版会保留。\n\n{target}\n\n生成过程中请保持命令窗口开启。',parent=window):
            return
        build.build(Path(src), target)
        messagebox.showinfo('素弦 · H7',
            f'已生成并校验\n{target}\n\n确认游戏已退出，再通过 Timbre 导入新目录。'
            '\n只穿戴新副本，保留原版方便切换。',parent=window)
    except Exception as e:
        messagebox.showerror('无法生成副本', f'{e}\n\n请查看 docs/INSTALL.md。',parent=window)
        raise
    finally:
        window.destroy()

if __name__ == '__main__':
    main()
