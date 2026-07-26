"""
密码哈希工具
使用 hashlib + uuid 作为 salt，避免 passlib/bcrypt 兼容性问题
"""
import hashlib
import secrets


def get_hashed_password(password: str) -> str:
    """
    生成密码哈希，格式为: salt$sha256_hash
    """
    salt = secrets.token_hex(16)
    hash_str = hashlib.sha256((salt + password).encode()).hexdigest()
    return f"{salt}${hash_str}"


def verify_password(password: str, hashed_pass: str) -> bool:
    """
    校验密码
    """
    if '$' not in hashed_pass:
        return False
    salt, stored_hash = hashed_pass.split('$', 1)
    computed_hash = hashlib.sha256((salt + password).encode()).hexdigest()
    return computed_hash == stored_hash
