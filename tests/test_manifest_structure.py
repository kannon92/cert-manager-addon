"""Offline regression checks for AddOnTemplate feedback configuration.

Run with: python3 -m unittest discover -s tests -v
Requires PyYAML. These targeted checks do not replace server-side CRD validation.
"""

from pathlib import Path
import unittest

import yaml


TEMPLATE = Path(__file__).resolve().parents[1] / "manifests" / "04-addontemplate.yaml"


class AddOnTemplateTests(unittest.TestCase):
    def setUp(self):
        with TEMPLATE.open() as stream:
            self.template = yaml.safe_load(stream)
        self.agent = self.template["spec"]["agentSpec"]

    def test_manifest_configs_is_a_sibling_of_workload(self):
        self.assertNotIn(
            "manifestConfigs", self.agent["workload"],
            "manifestConfigs belongs under spec.agentSpec, not spec.agentSpec.workload",
        )
        self.assertIn("manifestConfigs", self.agent)
        self.assertTrue(self.agent["manifestConfigs"])

    def test_subscription_feedback_targets_the_deployed_resource(self):
        subscriptions = [manifest for manifest in self.agent["workload"]["manifests"]
                         if manifest.get("kind") == "Subscription"]
        self.assertEqual(len(subscriptions), 1)
        subscription = subscriptions[0]
        identifier = {
            "group": subscription["apiVersion"].split("/")[0],
            "resource": "subscriptions",
            "name": subscription["metadata"]["name"],
            "namespace": subscription["metadata"]["namespace"],
        }
        configs = [config for config in self.agent.get("manifestConfigs", [])
                   if config["resourceIdentifier"] == identifier]
        self.assertEqual(len(configs), 1, "expected feedback for the deployed Subscription")
        paths = {entry["name"]: entry["path"]
                 for rule in configs[0]["feedbackRules"] if rule["type"] == "JSONPaths"
                 for entry in rule["jsonPaths"]}
        self.assertEqual(paths.get("installedCSV"), ".status.installedCSV")
        self.assertEqual(paths.get("state"), ".status.state")


if __name__ == "__main__":
    unittest.main()
