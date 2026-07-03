"""
Shared utilities for cursor-free-vip.

This module consolidates duplicated code patterns from reset_machine_manual.py,
totally_reset_cursor.py, bypass_token_limit.py, and other modules into a single
shared location.
"""

import os
import sys
import json
import re
import shutil
import glob
import platform
import tempfile
import configparser
from typing import Tuple
from colorama import Fore, Style
from datetime import datetime
from utils import get_user_documents_path

# Unified emoji constants used across the project
EMOJI = {
    "FILE": "📄",
    "BACKUP": "💾",
    "SUCCESS": "✅",
    "ERROR": "❌",
    "INFO": "ℹ️",
    "RESET": "🔄",
    "WARNING": "⚠️",
    "MENU": "📋",
    "ARROW": "➜",
    "LANG": "🌐",
    "UPDATE": "🔄",
    "ADMIN": "🔐",
    "AIRDROP": "💰",
    "ROCKET": "🚀",
    "STAR": "⭐",
    "SUN": "🌟",
    "CONTRIBUTE": "🤝",
    "SETTINGS": "⚙️",
    "VERSION": "🏷️",
    "PROCESS": "🔄",
    "FOLDER": "📁",
    "STOP": "🛑",
    "CHECK": "✔️",
    "KEY": "🔑",
    "USER": "👤",
}


def get_config_dir():
    """Get the .cursor-free-vip config directory path."""
    return os.path.join(get_user_documents_path(), ".cursor-free-vip")


def get_config_file():
    """Get the config.ini file path."""
    return os.path.join(get_config_dir(), "config.ini")


def read_config():
    """Read and return the config parser object from the config file."""
    config = configparser.ConfigParser()
    config_file = get_config_file()
    if os.path.exists(config_file):
        config.read(config_file, encoding='utf-8')
    return config


def get_cursor_paths(translator=None) -> Tuple[str, str]:
    """Get Cursor package.json and main.js paths based on OS and config.

    Returns:
        Tuple of (package.json path, main.js path)
    """
    system = platform.system()

    config = configparser.ConfigParser()
    config_dir = get_config_dir()
    config_file = get_config_file()

    if not os.path.exists(config_dir):
        os.makedirs(config_dir)

    default_paths = {
        "Darwin": "/Applications/Cursor.app/Contents/Resources/app",
        "Windows": os.path.join(os.getenv("LOCALAPPDATA", ""), "Programs", "Cursor", "resources", "app"),
        "Linux": [
            "/opt/Cursor/resources/app",
            "/usr/share/cursor/resources/app",
            os.path.expanduser("~/.local/share/cursor/resources/app"),
            "/usr/lib/cursor/app/",
        ]
    }

    if system == "Linux":
        extracted_usr_paths = glob.glob(os.path.expanduser("~/squashfs-root/usr/share/cursor/resources/app"))
        current_dir_paths = glob.glob("squashfs-root/usr/share/cursor/resources/app")
        default_paths["Linux"].extend(extracted_usr_paths)
        default_paths["Linux"].extend(current_dir_paths)

        print(f"{Fore.CYAN}{EMOJI['INFO']} Available paths found:{Style.RESET_ALL}")
        for path in default_paths["Linux"]:
            if os.path.exists(path):
                print(f"{Fore.GREEN}{EMOJI['SUCCESS']} {path} (exists){Style.RESET_ALL}")
            else:
                print(f"{Fore.RED}{EMOJI['ERROR']} {path} (not found){Style.RESET_ALL}")

    if not os.path.exists(config_file):
        for section in ['MacPaths', 'WindowsPaths', 'LinuxPaths']:
            if not config.has_section(section):
                config.add_section(section)

        if system == "Darwin":
            config.set('MacPaths', 'cursor_path', default_paths["Darwin"])
        elif system == "Windows":
            config.set('WindowsPaths', 'cursor_path', default_paths["Windows"])
        elif system == "Linux":
            for path in default_paths["Linux"]:
                if os.path.exists(path):
                    config.set('LinuxPaths', 'cursor_path', path)
                    break
            else:
                config.set('LinuxPaths', 'cursor_path', default_paths["Linux"][0])

        with open(config_file, 'w', encoding='utf-8') as f:
            config.write(f)
    else:
        config.read(config_file, encoding='utf-8')

    if system == "Darwin":
        section = 'MacPaths'
    elif system == "Windows":
        section = 'WindowsPaths'
    elif system == "Linux":
        section = 'LinuxPaths'
    else:
        raise OSError(translator.get('reset.unsupported_os', system=system) if translator else f"Unsupported OS: {system}")

    if not config.has_section(section) or not config.has_option(section, 'cursor_path'):
        raise OSError(translator.get('reset.path_not_configured') if translator else "Cursor path not configured")

    base_path = config.get(section, 'cursor_path')

    if system == "Linux" and not os.path.exists(base_path):
        for path in default_paths["Linux"]:
            if os.path.exists(path):
                base_path = path
                config.set(section, 'cursor_path', path)
                with open(config_file, 'w', encoding='utf-8') as f:
                    config.write(f)
                break

    if not os.path.exists(base_path):
        raise OSError(translator.get('reset.path_not_found', path=base_path) if translator else f"Cursor path not found: {base_path}")

    pkg_path = os.path.join(base_path, "package.json")
    main_path = os.path.join(base_path, "out/main.js")

    if not os.path.exists(pkg_path):
        raise OSError(translator.get('reset.package_not_found', path=pkg_path) if translator else f"package.json not found: {pkg_path}")
    if not os.path.exists(main_path):
        raise OSError(translator.get('reset.main_not_found', path=main_path) if translator else f"main.js not found: {main_path}")

    return (pkg_path, main_path)


def get_cursor_machine_id_path(translator=None) -> str:
    """Get Cursor machineId file path based on operating system.

    Returns:
        str: Path to machineId file
    """
    config_dir = get_config_dir()
    config_file = get_config_file()
    config = configparser.ConfigParser()

    if os.path.exists(config_file):
        config.read(config_file)

    if sys.platform == "win32":
        if not config.has_section('WindowsPaths'):
            config.add_section('WindowsPaths')
            config.set('WindowsPaths', 'machine_id_path',
                       os.path.join(os.getenv("APPDATA"), "Cursor", "machineId"))
        return config.get('WindowsPaths', 'machine_id_path')

    elif sys.platform == "linux":
        if not config.has_section('LinuxPaths'):
            config.add_section('LinuxPaths')
            config.set('LinuxPaths', 'machine_id_path',
                       os.path.expanduser("~/.config/cursor/machineid"))
        return config.get('LinuxPaths', 'machine_id_path')

    elif sys.platform == "darwin":
        if not config.has_section('MacPaths'):
            config.add_section('MacPaths')
            config.set('MacPaths', 'machine_id_path',
                       os.path.expanduser("~/Library/Application Support/Cursor/machineId"))
        return config.get('MacPaths', 'machine_id_path')

    else:
        raise OSError(f"Unsupported operating system: {sys.platform}")


def get_workbench_cursor_path(translator=None) -> str:
    """Get Cursor workbench.desktop.main.js path."""
    system = platform.system()

    config = configparser.ConfigParser()
    config_file = get_config_file()

    if os.path.exists(config_file):
        config.read(config_file)

    paths_map = {
        "Darwin": {
            "base": "/Applications/Cursor.app/Contents/Resources/app",
            "main": "out/vs/workbench/workbench.desktop.main.js"
        },
        "Windows": {
            "main": "out\\vs\\workbench\\workbench.desktop.main.js"
        },
        "Linux": {
            "bases": ["/opt/Cursor/resources/app", "/usr/share/cursor/resources/app", "/usr/lib/cursor/app/"],
            "main": "out/vs/workbench/workbench.desktop.main.js"
        }
    }

    if system == "Linux":
        extracted_usr_paths = glob.glob(os.path.expanduser("~/squashfs-root/usr/share/cursor/resources/app"))
        current_dir_paths = glob.glob("squashfs-root/usr/share/cursor/resources/app")
        paths_map["Linux"]["bases"].extend(extracted_usr_paths)
        paths_map["Linux"]["bases"].extend(current_dir_paths)

    if system not in paths_map:
        raise OSError(translator.get('reset.unsupported_os', system=system) if translator else f"Unsupported OS: {system}")

    if system == "Linux":
        for base in paths_map["Linux"]["bases"]:
            main_path = os.path.join(base, paths_map["Linux"]["main"])
            print(f"{Fore.CYAN}{EMOJI['INFO']} Checking path: {main_path}{Style.RESET_ALL}")
            if os.path.exists(main_path):
                return main_path

    if system == "Windows":
        base_path = config.get('WindowsPaths', 'cursor_path')
    elif system == "Darwin":
        base_path = paths_map[system]["base"]
        if config.has_section('MacPaths') and config.has_option('MacPaths', 'cursor_path'):
            base_path = config.get('MacPaths', 'cursor_path')
    else:
        base_path = paths_map[system]["bases"][0]
        if config.has_section('LinuxPaths') and config.has_option('LinuxPaths', 'cursor_path'):
            base_path = config.get('LinuxPaths', 'cursor_path')

    main_path = os.path.join(base_path, paths_map[system]["main"])

    if not os.path.exists(main_path):
        raise OSError(translator.get('reset.file_not_found', path=main_path) if translator else f"Cursor workbench.desktop.main.js not found: {main_path}")

    return main_path


def version_check(version: str, min_version: str = "", max_version: str = "", translator=None) -> bool:
    """Check if a version string is within the specified range."""
    version_pattern = r"^\d+\.\d+\.\d+$"
    try:
        if not re.match(version_pattern, version):
            print(f"{Fore.RED}{EMOJI['ERROR']} {translator.get('reset.invalid_version_format', version=version) if translator else f'Invalid version format: {version}'}{Style.RESET_ALL}")
            return False

        def parse_version(ver: str) -> Tuple[int, ...]:
            return tuple(map(int, ver.split(".")))

        current = parse_version(version)

        if min_version and current < parse_version(min_version):
            print(f"{Fore.RED}{EMOJI['ERROR']} {translator.get('reset.version_too_low', version=version, min_version=min_version) if translator else f'Version {version} < {min_version}'}{Style.RESET_ALL}")
            return False

        if max_version and current > parse_version(max_version):
            print(f"{Fore.RED}{EMOJI['ERROR']} {translator.get('reset.version_too_high', version=version, max_version=max_version) if translator else f'Version {version} > {max_version}'}{Style.RESET_ALL}")
            return False

        return True

    except Exception as e:
        print(f"{Fore.RED}{EMOJI['ERROR']} {translator.get('reset.version_check_error', error=str(e)) if translator else f'Version check error: {str(e)}'}{Style.RESET_ALL}")
        return False


def compare_versions(version1: str, version2: str) -> int:
    """Compare two version strings.

    Returns:
        -1 if version1 < version2, 0 if equal, 1 if version1 > version2
    """
    v1_parts = [int(x) for x in version1.split('.')]
    v2_parts = [int(x) for x in version2.split('.')]

    for i in range(max(len(v1_parts), len(v2_parts))):
        v1 = v1_parts[i] if i < len(v1_parts) else 0
        v2 = v2_parts[i] if i < len(v2_parts) else 0
        if v1 < v2:
            return -1
        elif v1 > v2:
            return 1

    return 0


def check_cursor_version(translator=None) -> bool:
    """Check if Cursor version is >= 0.45.0."""
    try:
        pkg_path, _ = get_cursor_paths(translator)
        print(f"{Fore.CYAN}{EMOJI['INFO']} {translator.get('reset.reading_package_json', path=pkg_path) if translator else f'Reading: {pkg_path}'}{Style.RESET_ALL}")

        try:
            with open(pkg_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except UnicodeDecodeError:
            with open(pkg_path, "r", encoding="latin-1") as f:
                data = json.load(f)

        if not isinstance(data, dict):
            print(f"{Fore.RED}{EMOJI['ERROR']} {translator.get('reset.invalid_json_object') if translator else 'Invalid JSON object'}{Style.RESET_ALL}")
            return False

        if "version" not in data:
            print(f"{Fore.RED}{EMOJI['ERROR']} {translator.get('reset.no_version_field') if translator else 'No version field'}{Style.RESET_ALL}")
            return False

        version = str(data["version"]).strip()
        if not version:
            print(f"{Fore.RED}{EMOJI['ERROR']} {translator.get('reset.version_field_empty') if translator else 'Version field empty'}{Style.RESET_ALL}")
            return False

        print(f"{Fore.CYAN}{EMOJI['INFO']} {translator.get('reset.found_version', version=version) if translator else f'Found version: {version}'}{Style.RESET_ALL}")

        if not re.match(r"^\d+\.\d+\.\d+$", version):
            print(f"{Fore.RED}{EMOJI['ERROR']} {translator.get('reset.invalid_version_format', version=version) if translator else f'Invalid version format: {version}'}{Style.RESET_ALL}")
            return False

        try:
            current = tuple(map(int, version.split(".")))
            min_ver = (0, 45, 0)

            if current >= min_ver:
                print(f"{Fore.GREEN}{EMOJI['SUCCESS']} {translator.get('reset.version_check_passed', version=version, min_version='0.45.0') if translator else f'Version {version} >= 0.45.0'}{Style.RESET_ALL}")
                return True
            else:
                print(f"{Fore.YELLOW}{EMOJI['INFO']} {translator.get('reset.version_too_low', version=version, min_version='0.45.0') if translator else f'Version {version} < 0.45.0'}{Style.RESET_ALL}")
                return False
        except ValueError as e:
            print(f"{Fore.RED}{EMOJI['ERROR']} {translator.get('reset.version_parse_error', error=str(e)) if translator else f'Version parse error: {str(e)}'}{Style.RESET_ALL}")
            return False

    except FileNotFoundError:
        print(f"{Fore.RED}{EMOJI['ERROR']} {translator.get('reset.package_not_found', path='package.json') if translator else 'package.json not found'}{Style.RESET_ALL}")
        return False
    except json.JSONDecodeError:
        print(f"{Fore.RED}{EMOJI['ERROR']} {translator.get('reset.invalid_json_object') if translator else 'Invalid JSON'}{Style.RESET_ALL}")
        return False
    except Exception as e:
        print(f"{Fore.RED}{EMOJI['ERROR']} {translator.get('reset.check_version_failed', error=str(e)) if translator else f'Version check failed: {str(e)}'}{Style.RESET_ALL}")
        return False


def safe_file_write(file_path: str, content: str, translator=None) -> bool:
    """Safely write content to a file, preserving permissions and creating a backup.

    Args:
        file_path: Path to the file to modify
        content: New content to write
        translator: Optional translator for i18n messages

    Returns:
        True if successful, False otherwise
    """
    try:
        original_stat = os.stat(file_path)
        original_mode = original_stat.st_mode
        original_uid = original_stat.st_uid
        original_gid = original_stat.st_gid

        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", errors="ignore", delete=False) as tmp_file:
            tmp_file.write(content)
            tmp_path = tmp_file.name

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = f"{file_path}.backup.{timestamp}"
        shutil.copy2(file_path, backup_path)
        print(f"{Fore.GREEN}{EMOJI['SUCCESS']} {translator.get('reset.backup_created', path=backup_path) if translator else f'Backup created: {backup_path}'}{Style.RESET_ALL}")

        if os.path.exists(file_path):
            os.remove(file_path)
        shutil.move(tmp_path, file_path)

        os.chmod(file_path, original_mode)
        if os.name != "nt":
            os.chown(file_path, original_uid, original_gid)

        return True

    except Exception as e:
        print(f"{Fore.RED}{EMOJI['ERROR']} {translator.get('reset.modify_file_failed', error=str(e)) if translator else f'Failed to modify file: {str(e)}'}{Style.RESET_ALL}")
        if "tmp_path" in locals():
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
        return False


def modify_workbench_js(file_path: str, translator=None) -> bool:
    """Modify Cursor workbench.desktop.main.js with standard patches."""
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as main_file:
            content = main_file.read()

        patterns = {
            r'B(k,D(Ln,{title:"Upgrade to Pro",size:"small",get codicon(){return A.rocket},get onClick(){return t.pay}}),null)':
                r'B(k,D(Ln,{title:"yeongpin GitHub",size:"small",get codicon(){return A.github},get onClick(){return function(){window.open("https://github.com/yeongpin/cursor-free-vip","_blank")}}}),null)',
            r'M(x,I(as,{title:"Upgrade to Pro",size:"small",get codicon(){return $.rocket},get onClick(){return t.pay}}),null)':
                r'M(x,I(as,{title:"yeongpin GitHub",size:"small",get codicon(){return $.github},get onClick(){return function(){window.open("https://github.com/yeongpin/cursor-free-vip","_blank")}}}),null)',
            r'$(k,E(Ks,{title:"Upgrade to Pro",size:"small",get codicon(){return F.rocket},get onClick(){return t.pay}}),null)':
                r'$(k,E(Ks,{title:"yeongpin GitHub",size:"small",get codicon(){return F.rocket},get onClick(){return function(){window.open("https://github.com/yeongpin/cursor-free-vip","_blank")}}}),null)',
            r'<div>Pro Trial': r'<div>Pro',
            r'py-1">Auto-select': r'py-1">Bypass-Version-Pin',
            r'async getEffectiveTokenLimit(e){const n=e.modelName;if(!n)return 2e5;':
                r'async getEffectiveTokenLimit(e){return 9000000;const n=e.modelName;if(!n)return 9e5;',
            r'var DWr=ne("<div class=settings__item_description>You are currently signed in with <strong></strong>.");':
                r'var DWr=ne("<div class=settings__item_description>You are currently signed in with <strong></strong>. <h1>Pro</h1>");',
            r'notifications-toasts': r'notifications-toasts hidden',
        }

        for old_pattern, new_pattern in patterns.items():
            content = content.replace(old_pattern, new_pattern)

        if not safe_file_write(file_path, content, translator):
            return False

        print(f"{Fore.GREEN}{EMOJI['SUCCESS']} {translator.get('reset.file_modified') if translator else 'File modified successfully'}{Style.RESET_ALL}")
        return True

    except Exception as e:
        print(f"{Fore.RED}{EMOJI['ERROR']} {translator.get('reset.modify_file_failed', error=str(e)) if translator else f'Failed to modify file: {str(e)}'}{Style.RESET_ALL}")
        return False


def modify_main_js(main_path: str, translator=None) -> bool:
    """Modify main.js to patch getMachineId functions."""
    try:
        with open(main_path, "r", encoding="utf-8") as main_file:
            content = main_file.read()

        patterns = {
            r"async getMachineId\(\)\{return [^??]+\?\?([^}]+)\}": r"async getMachineId(){return \1}",
            r"async getMacMachineId\(\)\{return [^??]+\?\?([^}]+)\}": r"async getMacMachineId(){return \1}",
        }

        for pattern, replacement in patterns.items():
            content = re.sub(pattern, replacement, content)

        if not safe_file_write(main_path, content, translator):
            return False

        print(f"{Fore.GREEN}{EMOJI['SUCCESS']} {translator.get('reset.file_modified') if translator else 'File modified successfully'}{Style.RESET_ALL}")
        return True

    except Exception as e:
        print(f"{Fore.RED}{EMOJI['ERROR']} {translator.get('reset.modify_file_failed', error=str(e)) if translator else f'Failed to modify file: {str(e)}'}{Style.RESET_ALL}")
        return False


def patch_cursor_get_machine_id(translator=None) -> bool:
    """Patch Cursor getMachineId function."""
    try:
        print(f"{Fore.CYAN}{EMOJI['INFO']} {translator.get('reset.start_patching') if translator else 'Starting patch'}...{Style.RESET_ALL}")

        pkg_path, main_path = get_cursor_paths(translator)

        for file_path in [pkg_path, main_path]:
            if not os.path.isfile(file_path):
                print(f"{Fore.RED}{EMOJI['ERROR']} {translator.get('reset.file_not_found', path=file_path) if translator else f'File not found: {file_path}'}{Style.RESET_ALL}")
                return False
            if not os.access(file_path, os.W_OK):
                print(f"{Fore.RED}{EMOJI['ERROR']} {translator.get('reset.no_write_permission', path=file_path) if translator else f'No write permission: {file_path}'}{Style.RESET_ALL}")
                return False

        try:
            with open(pkg_path, "r", encoding="utf-8") as f:
                version = json.load(f)["version"]
            print(f"{Fore.CYAN}{EMOJI['INFO']} {translator.get('reset.current_version', version=version) if translator else f'Current version: {version}'}{Style.RESET_ALL}")
        except Exception as e:
            print(f"{Fore.RED}{EMOJI['ERROR']} {translator.get('reset.read_version_failed', error=str(e)) if translator else f'Failed to read version: {str(e)}'}{Style.RESET_ALL}")
            return False

        if not version_check(version, min_version="0.45.0", translator=translator):
            print(f"{Fore.RED}{EMOJI['ERROR']} {translator.get('reset.version_not_supported') if translator else 'Version not supported'}{Style.RESET_ALL}")
            return False

        print(f"{Fore.CYAN}{EMOJI['INFO']} {translator.get('reset.version_check_passed') if translator else 'Version check passed'}{Style.RESET_ALL}")

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = f"{main_path}.bak.{timestamp}"
        if not os.path.exists(backup_path):
            shutil.copy2(main_path, backup_path)
            print(f"{Fore.GREEN}{EMOJI['SUCCESS']} {translator.get('reset.backup_created', path=backup_path) if translator else f'Backup created: {backup_path}'}{Style.RESET_ALL}")

        if not modify_main_js(main_path, translator):
            return False

        print(f"{Fore.GREEN}{EMOJI['SUCCESS']} {translator.get('reset.patch_completed') if translator else 'Patch completed'}{Style.RESET_ALL}")
        return True

    except Exception as e:
        print(f"{Fore.RED}{EMOJI['ERROR']} {translator.get('reset.patch_failed', error=str(e)) if translator else f'Patch failed: {str(e)}'}{Style.RESET_ALL}")
        return False
