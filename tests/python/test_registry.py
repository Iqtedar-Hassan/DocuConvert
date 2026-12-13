import unittest

from converter.registry import load_registry, route_capabilities


class RegistryTests(unittest.TestCase):
    def test_every_registered_route_has_a_capability(self):
        registry_routes = load_registry()["routes"]
        capabilities = route_capabilities()
        route_keys = {(route["source"], route["target"]) for route in registry_routes}
        capability_keys = {(route["source"], route["target"]) for route in capabilities}
        self.assertEqual(route_keys, capability_keys)

    def test_pdf_routes_cover_text_editable_and_image_output(self):
        registry = load_registry()
        pdf_routes = [route for route in registry["routes"] if route["source"] == "pdf"]
        self.assertEqual(
            {route["target"] for route in pdf_routes},
            {"docx", "txt", "jpg", "png"},
        )
        image_routes = [route for route in pdf_routes if route["target"] in {"jpg", "png"}]
        self.assertTrue(all("ZIP archive" in route["description"] for route in image_routes))

    def test_legacy_office_routes_are_registered(self):
        registry = load_registry()
        route_keys = {
            (route["source"], route["target"])
            for route in registry["routes"]
        }
        self.assertIn(("doc", "docx"), route_keys)
        self.assertIn(("ppt", "pptx"), route_keys)
        self.assertIn(("xls", "xlsx"), route_keys)


if __name__ == "__main__":
    unittest.main()
