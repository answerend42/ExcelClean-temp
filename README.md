# Excel Cleaner（括号/空白行整行删除）

清洗规则：**只要某一行出现括号 `()（）` 或出现空白单元格（包含 `NaN` / 空字符串 / 仅空格），该行整行删除**。  
输出仅保留以下列（按顺序）：`城市`、`站点名称`、`时间`、`PM10(ug/m3)`、`风速(m/s)`、`风向(deg)`、`PM2.5(ug/m3)`。  
输出到输入目录下的 `处理完成_Cleaned/`（保持原文件名，统一输出为 `.xlsx`）。

## 本地运行（用于验证）

```bash
python clean_strict.py data
```

输出会在 `data/处理完成_Cleaned/`。

## 可执行文件使用方式

把 `ExcelCleaner.exe`（Windows）或 `ExcelCleaner.bin`（macOS）放到需要处理的 Excel 文件所在文件夹，直接运行即可；程序会在同目录生成 `处理完成_Cleaned/`。

## GitHub Actions 自动打包（Windows + macOS）

仓库已包含工作流：`.github/workflows/build.yml`。你只需要把本项目推到 GitHub：

```bash
git init
git add .
git commit -m "Excel cleaner"
git branch -M main
git remote add origin <你的GitHub仓库地址>
git push -u origin main
```

然后到 GitHub 仓库的 **Actions** 页面下载产物：
- Windows：`ExcelCleaner.exe`
- macOS：`ExcelCleaner.bin`

## 手动用 Nuitka 打包（可选）

```bash
python -m pip install -r requirements.txt
python -m nuitka --standalone --onefile --assume-yes-for-downloads --enable-plugin=numpy --output-filename=ExcelCleaner --output-dir=build clean_strict.py
```

产物在 `build/`。
