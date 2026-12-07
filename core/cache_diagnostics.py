from django.core.cache import cache, caches
from django.http import JsonResponse
from django.contrib.admin.views.decorators import staff_member_required


@staff_member_required
def redis_cache_check(request):
    test_key = "fast_cars_redis_diagnostic"

    try:
        cache.set(test_key, "CONNECTED", timeout=30)
        result = cache.get(test_key)

        if result == "CONNECTED":
            cache.delete(test_key)

            return JsonResponse({
                "status": "success",
                "message": "Cache connection is working.",
                "backend": caches["default"].__class__.__name__,
                "write_test": "passed",
                "read_test": "passed",
                "delete_test": "passed",
            })

        return JsonResponse({
            "status": "error",
            "message": "Cache write/read test failed.",
        }, status=503)

    except Exception as error:
        return JsonResponse({
            "status": "error",
            "message": "Cache connection failed.",
            "error_type": type(error).__name__,
        }, status=503)