# -*- coding: utf-8 -*-
import argparse
import re
import sys
from pathlib import Path
from typing import Optional, Union

import pandas as pd

PAREN_REGEX = r"[()（）]"
KEEP_COLUMNS = [
    "城市",
    "站点名称",
    "时间",
    "PM10(ug/m3)",
    "风速(m/s)",
    "风向(deg)",
    "PM2.5(ug/m3)",
]


def _base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def _resolve_input_dir(input_arg: Optional[str]) -> Path:
    base_dir = _base_dir()
    if not input_arg:
        return base_dir

    input_path = Path(input_arg)
    if not input_path.is_absolute():
        input_path = base_dir / input_path
    return input_path.resolve()


def _parse_sheet(sheet: Optional[str]) -> Union[int, str]:
    if sheet is None:
        return 0
    try:
        return int(sheet)
    except ValueError:
        return sheet


def _list_excel_files(input_dir: Path, recursive: bool) -> list[Path]:
    patterns = ("*.xlsx", "*.xls")
    files: set[Path] = set()
    for pattern in patterns:
        if recursive:
            files.update(input_dir.rglob(pattern))
        else:
            files.update(input_dir.glob(pattern))

    return sorted(
        file
        for file in files
        if file.is_file()
        and not file.name.startswith("~$")
        and "处理完成_Cleaned" not in file.parts
    )


def _normalize_column_name(name: object) -> str:
    return re.sub(r"\s+", "", str(name)).strip()


def _select_keep_columns(df: pd.DataFrame) -> pd.DataFrame:
    normalized_to_original: dict[str, object] = {}
    for col in df.columns:
        normalized = _normalize_column_name(col)
        normalized_to_original.setdefault(normalized, col)

    missing = [
        col
        for col in KEEP_COLUMNS
        if _normalize_column_name(col) not in normalized_to_original
    ]
    if missing:
        raise KeyError(f"表格缺少必要列: {missing}")

    selected_original = [
        normalized_to_original[_normalize_column_name(col)] for col in KEEP_COLUMNS
    ]
    df_selected = df.loc[:, selected_original].copy()
    df_selected.columns = KEEP_COLUMNS
    return df_selected


def _clean_dataframe(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    original_rows = len(df)
    if original_rows == 0:
        return df, 0

    df_str = df.astype("string")
    blank_mask = df_str.apply(lambda col: col.isna() | col.str.strip().eq("")).any(axis=1)
    paren_mask = df_str.apply(
        lambda col: col.str.contains(PAREN_REGEX, regex=True, na=False)
    ).any(axis=1)

    drop_mask = blank_mask | paren_mask
    df_clean = df.loc[~drop_mask].copy()
    deleted_rows = original_rows - len(df_clean)
    return df_clean, deleted_rows


def process_files(
    input_dir: Path,
    output_dir_name: str,
    recursive: bool,
    sheet: Union[int, str],
) -> int:
    if not input_dir.exists() or not input_dir.is_dir():
        raise FileNotFoundError(f"输入目录不存在或不是文件夹: {input_dir}")

    output_dir = input_dir / output_dir_name
    output_dir.mkdir(parents=True, exist_ok=True)

    files = _list_excel_files(input_dir, recursive=recursive)

    print(f"工作目录: {_base_dir()}", flush=True)
    print(f"输入目录: {input_dir}", flush=True)
    print(f"输出目录: {output_dir}", flush=True)
    print(f"发现 {len(files)} 个表格文件等待处理...\n", flush=True)

    processed = 0
    for file_path in files:
        try:
            rel_path = file_path.relative_to(input_dir)
            print(f"正在读取: {rel_path}", flush=True)

            df = pd.read_excel(file_path, sheet_name=sheet)
            df = _select_keep_columns(df)
            df_clean, deleted_rows = _clean_dataframe(df)

            output_path = (output_dir / rel_path).with_suffix(".xlsx")
            output_path.parent.mkdir(parents=True, exist_ok=True)
            df_clean.to_excel(output_path, index=False)

            print(
                f"   -> 完成: 删除了 {deleted_rows} 行，剩余 {len(df_clean)} 行",
                flush=True,
            )
            processed += 1
        except Exception as exc:  # noqa: BLE001
            print(f"   -> !! 错误: {file_path.name} - {exc}", flush=True)

    print("\n-----------------------------", flush=True)
    print(
        f"全部处理完成：成功处理 {processed}/{len(files)} 个文件。请查看 [{output_dir_name}] 文件夹。",
        flush=True,
    )
    return 0 if processed == len(files) else 1


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Excel 清洗：仅保留指定列；含空白单元格或含括号（()（））的行将被整行删除。"
        ),
    )
    parser.add_argument(
        "input",
        nargs="?",
        default=None,
        help="输入目录（默认：程序所在目录）。相对路径会按程序所在目录解析。",
    )
    parser.add_argument(
        "--output-name",
        default="处理完成_Cleaned",
        help="输出文件夹名（创建在输入目录下）。默认：处理完成_Cleaned",
    )
    parser.add_argument(
        "--recursive",
        action="store_true",
        help="递归扫描子目录中的 Excel 文件。",
    )
    parser.add_argument(
        "--sheet",
        default=None,
        help="工作表（名称或序号，从 0 开始）。默认：第 1 个工作表",
    )
    parser.add_argument(
        "--pause",
        action="store_true",
        default=getattr(sys, "frozen", False),
        help="结束后暂停等待回车（默认：打包后程序为 True，脚本运行时为 False）。",
    )

    args = parser.parse_args(argv)

    try:
        input_dir = _resolve_input_dir(args.input)
        sheet = _parse_sheet(args.sheet)
        exit_code = process_files(
            input_dir=input_dir,
            output_dir_name=args.output_name,
            recursive=args.recursive,
            sheet=sheet,
        )
    except Exception as exc:  # noqa: BLE001
        print(f"运行失败: {exc}", flush=True)
        exit_code = 1

    if args.pause:
        try:
            input("按回车键退出...")
        except EOFError:
            pass
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
