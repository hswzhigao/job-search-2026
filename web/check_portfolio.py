"""Smoke-test public pages and anonymous workspace redirects without credentials."""
import sys
from http.client import HTTPSConnection
from urllib.parse import urlsplit


def check(origin):
    host = urlsplit(origin).netloc
    for path, status, target in [
        ("/", 200, "廖志高"),
        ("/about/", 200, "项目经历"),
        ("/demo/", 200, "虚构样本"),
        ("/architecture/", 200, "校验"),
        ("/portfolio/site.css", 200, ".hero"),
        ("/portfolio/demo.js", 200, "function choose"),
        ("/workspace/", 302, "/?view=home"),
        ("/?view=home", 302, "/account/"),
        ("/?view=resumes", 302, "/account/"),
        ("/mock-interview/", 302, "/account/"),
        ("/account/", 200, "/account/assets/"),
        ("/api/workspace/resumes", 401, ""),
    ]:
        conn = HTTPSConnection(host, timeout=10)
        conn.request("GET", path)
        response = conn.getresponse()
        body = response.read().decode()
        actual = response.getheader("Location", "") if status == 302 else body
        print(path, response.status)
        assert response.status == status and target in actual, path
        conn.close()


if __name__ == "__main__":
    check(sys.argv[1])
