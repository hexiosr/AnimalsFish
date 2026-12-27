# Decompiled with PyLingual (https://pylingual.io)
# Internal filename: 'src\\services\\language_service.py'
# Bytecode version: 3.12.0rc2 (3531)
# Source timestamp: 1970-01-01 00:00:00 UTC (0)

"""\n基于 OpenCC 的中文简繁转换服务。\n"""
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import shutil
import tempfile
import opencc
def _replace_phrases(text: str, replacements: tuple[tuple[str, str], ...]) -> str:
    """按顺序替换短语，统一处理地区词汇差异。"""
    if not text:
        return text
    else:
        for source, target in replacements:
            text = text.replace(source, target)
        return text
TAIWAN_TRADITIONAL_OVERRIDES: tuple[tuple[str, str], ...] = (('賬號', '帳號'),)
SIMPLIFIED_OVERRIDES: tuple[tuple[str, str], ...] = (('帳號', '账号'), ('賬號', '账号'), ('滑鼠', '鼠标'), ('螢幕', '屏幕'), ('萤幕', '屏幕'), ('介面', '界面'), ('軟體', '软件'), ('软体', '软件'), ('影片', '视频'))
def _is_ascii_path(path: Path) -> bool:
    try:
        str(path).encode('ascii')
    except UnicodeEncodeError:
        return False
    return True
def _get_opencc_source_dir() -> Path:
    return Path(opencc.__file__).resolve().parent / 'clib' / 'share' / 'opencc'
def _iter_opencc_safe_dirs():
    override_dir = os.environ.get('ANIMALSFISH_OPENCC_DIR')
    if override_dir:
        yield Path(override_dir)
    else:
        public_dir = Path(os.environ.get('PUBLIC', 'C:\\Users\\Public'))
        program_data_dir = Path(os.environ.get('ProgramData', 'C:\\ProgramData'))
        yield (program_data_dir / 'AnimalsFish' / 'opencc')
        yield (public_dir / 'Documents' / 'AnimalsFish' / 'opencc')
        yield (Path(tempfile.gettempdir()) / 'AnimalsFish' / 'opencc')
def _sync_opencc_files(source_dir: Path, target_dir: Path):
    target_dir.mkdir(parents=True, exist_ok=True)
    for source_path in source_dir.iterdir():
        if source_path.is_file():
            shutil.copy2(source_path, target_dir / source_path.name)
def _prepare_opencc_config(config: str) -> str | None:
    config_name = config if config.endswith('.json') else f'{config}.json'
    source_dir = _get_opencc_source_dir()
    if not source_dir.is_dir():
        return
    else:
        for target_dir in _iter_opencc_safe_dirs():
            if not _is_ascii_path(target_dir):
                continue
            else:
                try:
                    _sync_opencc_files(source_dir, target_dir)
                except OSError:
                    pass
                else:
                    config_path = target_dir / config_name
                    if config_path.is_file():
                        return str(config_path)
        return None
def _create_opencc_converter(config: str) -> tuple[opencc.OpenCC, str]:
    errors = []
    safe_config_path = _prepare_opencc_config(config)
    if safe_config_path:
        try:
            return (opencc.OpenCC(safe_config_path), safe_config_path)
        except RuntimeError as exc:
            errors.append(f'safe config failed: {exc}')
        else:
            pass
    try:
        return (opencc.OpenCC(config), config)
    except RuntimeError as exc:
        errors.append(f'default config failed: {exc}')
    else:
        pass
    error_message = '; '.join(errors) if errors else 'unknown error'
    raise RuntimeError(f'OpenCC initialization failed: {error_message}')
class LanguageService:
    """应用级中文语言转换服务。"""
    SIMPLIFIED = 'simplified'
    TRADITIONAL = 'traditional'
    _instance = None
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    def __init__(self):
        if self._initialized:
            return
        else:
            self._initialized = True
            self._current_language = self.SIMPLIFIED
            self._converter_s2t, self._converter_s2t_path = _create_opencc_converter('s2twp')
            self._converter_t2s, self._converter_t2s_path = _create_opencc_converter('tw2s')
            self._executor = ThreadPoolExecutor(max_workers=4)
            self._cache = {}
            self._pending_futures = []
            self._registered_texts = set()
    @property
    def current_language(self) -> str:
        return self._current_language
    def set_language(self, lang: str):
        if lang == self.TRADITIONAL:
            self._current_language = self.TRADITIONAL
        else:
            self._current_language = self.SIMPLIFIED
    def is_traditional(self) -> bool:
        return self._current_language == self.TRADITIONAL
    def is_simplified(self) -> bool:
        return self._current_language == self.SIMPLIFIED
    def _normalize_traditional_text(self, text: str) -> str:
        """统一台湾繁体用词，补足 OpenCC 默认结果。"""
        return _replace_phrases(text, TAIWAN_TRADITIONAL_OVERRIDES)
    def _normalize_simplified_text(self, text: str) -> str:
        """把台湾繁体常用词还原回项目里的简体写法。"""
        return _replace_phrases(text, SIMPLIFIED_OVERRIDES)
    def convert_text(self, text: str) -> str:
        if not text or not isinstance(text, str):
            return text
        else:
            if self._current_language == self.SIMPLIFIED:
                return text
            else:
                cache_key = (self._current_language, text)
                if cache_key in self._cache:
                    return self._cache[cache_key]
                else:
                    result = self._normalize_traditional_text(self._converter_s2t.convert(text))
                    self._cache[cache_key] = result
                    return result
    def convert_batch(self, texts: list[str]) -> list[str]:
        if self._current_language == self.SIMPLIFIED:
            return texts
        else:
            if not texts:
                return texts
            else:
                results = []
                texts_to_convert = []
                indices = []
                for index, text in enumerate(texts):
                    if not text or not isinstance(text, str):
                        results.append(text)
                        continue
                    else:
                        cache_key = (self._current_language, text)
                        if cache_key in self._cache:
                            results.append(self._cache[cache_key])
                        else:
                            texts_to_convert.append(text)
                            indices.append(index)
                            results.append(None)
                if texts_to_convert:
                    futures = [self._executor.submit(self._converter_s2t.convert, text) for text in texts_to_convert]
                    for index, future in enumerate(futures):
                        result = self._normalize_traditional_text(future.result())
                        text = texts_to_convert[index]
                        cache_key = (self._current_language, text)
                        self._cache[cache_key] = result
                        results[indices[index]] = result
                return results
    def preload_texts(self, texts: list[str]):
        if self._current_language == self.SIMPLIFIED or not texts:
            return None
        else:
            future = self._executor.submit(self.convert_batch, texts)
            self._pending_futures.append(future)
            self._pending_futures = [item for item in self._pending_futures if not item.done()]
    def register_texts(self, texts: list[str]):
        for text in texts:
            if text and isinstance(text, str):
                    self._registered_texts.add(text)
    def get_registered_texts(self) -> list[str]:
        return list(self._registered_texts)
    def preload_registered_texts(self):
        if self._registered_texts:
            self.preload_texts(list(self._registered_texts))
    def clear_cache(self):
        self._cache.clear()
    def to_simplified(self, text: str) -> str:
        if not text or not isinstance(text, str):
            return text
        else:
            cache_key = ('simplified', text)
            if cache_key in self._cache:
                return self._cache[cache_key]
            else:
                result = self._normalize_simplified_text(self._converter_t2s.convert(text))
                self._cache[cache_key] = result
                return result
    def to_traditional(self, text: str) -> str:
        if not text or not isinstance(text, str):
            return text
        else:
            cache_key = ('traditional', text)
            if cache_key in self._cache:
                return self._cache[cache_key]
            else:
                result = self._normalize_traditional_text(self._converter_s2t.convert(text))
                self._cache[cache_key] = result
                return result
    def shutdown(self):
        self._executor.shutdown(wait=False)
language_service = LanguageService()
def L(text: str) -> str:
    return language_service.convert_text(text)