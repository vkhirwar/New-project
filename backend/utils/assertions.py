def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(f'ASSERT_FAIL: {message}')
