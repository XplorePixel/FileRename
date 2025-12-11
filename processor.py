import os
import re
from typing import List, Dict, Tuple


class Config:
    """存放用户参数配置"""

    def __init__(
        self,
        remove_spaces: bool = False,
        remove_brackets: bool = False,
        to_lower: bool = False,
        to_upper: bool = False,
        prefix: str = "",
        prefix_index: bool = False,
        prefix_num: str = "",
        suffix: str = "",
        replace_map: Dict[str, str] = None,
        extensions: List[str] = None,
    ):
        self.remove_spaces = remove_spaces
        self.remove_brackets = remove_brackets
        self.to_lower = to_lower
        self.to_upper = to_upper
        self.prefix = prefix or ""
        self.prefix_index = prefix_index
        self.prefix_num = prefix_num or ""
        self.suffix = suffix or ""
        self.replace_map = replace_map or {}
        # extensions like ['.txt', '.jpg'] or None for all
        self.extensions = [e.lower() for e in extensions] if extensions else None


class FileReader:
    """从目录读取文件名（不递归）"""

    def __init__(self, directory: str, extensions: List[str] = None):
        self.directory = directory
        self.extensions = [e.lower() if e.startswith('.') else f'.{e.lower()}' for e in extensions] if extensions else None

    def list_files(self) -> List[str]:
        if not os.path.isdir(self.directory):
            return []
        items = []
        for name in os.listdir(self.directory):
            full = os.path.join(self.directory, name)
            if os.path.isfile(full):
                if self.extensions:
                    _, ext = os.path.splitext(name)
                    if ext.lower() in self.extensions:
                        items.append(name)
                else:
                    items.append(name)
        items.sort()
        return items


class FilenameProcessor:
    """处理文件名的类。调用 `process` 以返回新文件名。"""
    BRACKET_RE = re.compile(r"[\(\[\{（［｛]|[\)\]\}）］｝]") # 括号匹配，英文、中文
    MULTI_SPACE_RE = re.compile(r"\s+")

    def __init__(self, config: Config):
        self.config = config

    def process(self, name: str) -> str:
        """根据配置对单个文件名进行处理，返回新的文件名（只是名字，不会改变目录）。"""
        base, ext = os.path.splitext(name)
        s = base
        # replacements
        s = self._apply_replacements(s)
        # remove brackets
        if self.config.remove_brackets:
            s = self._remove_brackets(s)
        # remove spaces
        if self.config.remove_spaces:
            s = self._remove_spaces(s)
        else:
            # collapse repeated spaces
            s = self.MULTI_SPACE_RE.sub(' ', s).strip()
        # case changes
        if self.config.to_lower:
            s = s.lower()
        elif self.config.to_upper:
            s = s.upper()
        # prefix/suffix
        s = f"{self.config.prefix or ''}{s}{self.config.suffix or ''}"
        if self.config.prefix_index:
            s = self._prefix_index(s)
        # sanitize filename (remove forbidden chars on Windows: <>:\"/\\|?*)
        s = self._sanitize_filename(s)
        # remove duplicate symbols
        s = self._remove_duplicate_symbols(s)

        return f"{s}{ext}"

    def preview_many(self, names: List[str]) -> Dict[str, str]:
        mapping = {}
        for n in names:
            mapping[n] = self.process(n)
        return mapping

    def _remove_duplicate_symbols(self, s: str) -> str:
        """
        删除连续重复的符号（如 __ 或 ..），只保留一个
        """
        target_symbols = ['_', '.']
        
        # 正则表达式：匹配连续2个及以上的目标符号（需转义特殊符号，如 .）
        # 步骤1：对每个符号转义（避免正则特殊字符报错，比如 . 在正则中代表任意字符）
        escaped_symbols = [re.escape(sym) for sym in target_symbols]
        # 步骤2：构建正则模式（例如：\_{2,}|\.{2,} 匹配连续2个及以上的 _ 或 .）
        pattern = r'|'.join([f'{sym}{{2,}}' for sym in escaped_symbols])
        # 步骤3：编译正则（提高效率）
        dup_symbol_re = re.compile(pattern)
        
        # 替换逻辑：连续重复的符号 → 单个符号
        def replace_with_single(match):
            # match.group() 是匹配到的连续重复符号（如 "__"、"..."）
            # 取第一个字符（即目标符号本身）作为替换值
            return match.group()[0]
        # 执行替换并返回结果
        return dup_symbol_re.sub(replace_with_single, s)
    def _apply_replacements(self, s: str) -> str:
        '''映射替换'''
        for old, new in (self.config.replace_map or {}).items():
            if old == '':
                continue
            s = s.replace(old, new)
        return s

    def _remove_brackets(self, s: str) -> str:
        '''删除括号'''
        return self.BRACKET_RE.sub('_', s).strip()

    def _remove_spaces(self, s: str) -> str:
        '''删除空格'''
        return self.MULTI_SPACE_RE.sub('_', s)

    def _sanitize_filename(self, s: str) -> str:
        # remove characters that are invalid in Windows filenames
        forbidden = r'<>:"/\\|?*'
        return ''.join(ch for ch in s if ch not in forbidden)
    
    def _prefix_index(self, s: str) -> str:
        '''添加前缀编号'''
        index_str = str(self.config.prefix_num).zfill(2) if self.config.prefix_num.isdigit() else '01'
        s = f"{index_str}_{s}"
        if self.config.prefix_num.isdigit():
            self.config.prefix_num = str(int(self.config.prefix_num) + 1)
        return s
    
    def rename_files(self, directory: str, mapping: Dict[str, str]) -> List[Tuple[str, str]]:
        """执行重命名。返回实际重命名的列表 (old, new).
        如果目标名冲突，会在末尾追加序号避免覆盖。
        """
        applied = []
        dests = set()
        # Build set of existing target filenames to detect collisions (in target space and existing files)
        for name in os.listdir(directory):
            if os.path.isfile(os.path.join(directory, name)):
                dests.add(name)

        for old, new in mapping.items():
            if old == new:
                continue
            src = os.path.join(directory, old)
            if not os.path.exists(src):
                continue
            target = new
            # avoid overwriting: if target exists and is not the same file being renamed, add suffix
            base, ext = os.path.splitext(target)
            counter = 1
            candidate = target
            while candidate in dests:
                candidate = f"{base} ({counter}){ext}"
                counter += 1
            dst = os.path.join(directory, candidate)
            os.rename(src, dst)
            dests.discard(old)
            dests.add(candidate)
            applied.append((old, candidate))
        return applied


if __name__ == "__main__":
    print('processor module - not a runnable script. Import classes from it.')
