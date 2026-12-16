"""Route tests run directly against the Flask client in the test image."""
from lab import dc


def test_F01_login_page_and_head():
    dc("exec", "-T", "-u", "portal", "portal_a", "python", "-c", """
from app import app
with app.test_client() as client:
    response = client.get('/login')
    assert response.status_code == 200
    assert 'name="code"' in response.text
    assert 'name="password"' in response.text
    head = client.head('/login')
    assert head.status_code == 200 and head.data == b''
    assert head.content_length == len(response.data)
""")


def test_F06_home_after_logout():
    dc("exec", "-T", "-u", "portal", "portal_b", "python", "-c", """
from app import app
with app.test_client() as client:
    result = client.get('/', follow_redirects=True)
    assert [r.status_code for r in result.history] == [303]
    assert result.request.path == '/login'
""")
