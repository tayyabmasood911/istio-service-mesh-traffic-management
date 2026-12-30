import os
import unittest
import yaml


def load_docs(path):
    with open(path, "r", encoding="utf-8") as f:
        return [d for d in yaml.safe_load_all(f) if d]


class TestIstioManifests(unittest.TestCase):
    def test_core_files_exist(self):
        required = [
            "README.md",
            "Makefile",
            ".github/workflows/ci.yml",
            "config/production.env.example",
            "api-service-deployments.yaml",
            "authorization-policy.yaml",
            "destination-rule.yaml",
            "gateway.yaml",
            "service-entry-egress.yaml",
            "strict-mtls.yaml",
            "virtual-service.yaml",
        ]
        for path in required:
            self.assertTrue(os.path.exists(path), f"{path} must be present")

    def test_all_yaml_parses(self):
        for name in os.listdir("."):
            if name.endswith((".yaml", ".yml")):
                docs = load_docs(name)
                self.assertGreater(len(docs), 0, name)
                for doc in docs:
                    self.assertIn("apiVersion", doc, name)
                    self.assertIn("kind", doc, name)

    def test_traffic_targets_exist(self):
        app_docs = load_docs("api-service-deployments.yaml")
        deployments = [d for d in app_docs if d["kind"] == "Deployment"]
        versions = {d["spec"]["template"]["metadata"]["labels"]["version"] for d in deployments}
        svc = [d for d in app_docs if d["kind"] == "Service"][0]
        self.assertEqual(svc["metadata"]["name"], "api-service")
        svc_ports = {p["port"] for p in svc["spec"]["ports"]}

        dr = load_docs("destination-rule.yaml")[0]
        dr_subsets = {s["name"] for s in dr["spec"]["subsets"]}
        self.assertEqual(dr_subsets, versions)

        vs = load_docs("virtual-service.yaml")[0]
        for route in vs["spec"]["http"]:
            for dest in route["route"]:
                self.assertIn(dest["destination"]["subset"], dr_subsets)
                self.assertIn(dest["destination"]["port"]["number"], svc_ports)


if __name__ == "__main__":
    unittest.main()
