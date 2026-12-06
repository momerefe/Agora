import pytest


@pytest.fixture(autouse=True)
def _fast_tests(settings):
    # Şifre özetleme testlerde bilerek hızlı; gerçek sitede Django'nun güçlü varsayılanı kullanılır.
    settings.PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
    # Deneme sınırları testlerin birbirini etkilememesi için her testte sıfırdan başlar.
    from django.core.cache import cache

    cache.clear()
