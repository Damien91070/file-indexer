import ast
import unittest
from pathlib import Path

class PreviewImport(unittest.TestCase):
    def test_office_preview_module_scope(self):
        tree = ast.parse((Path(__file__).resolve().parents[1] / 'indexer.py').read_text(encoding='utf-8'))
        self.assertTrue(any(isinstance(node, ast.Import) and any(alias.name == 'office_preview' and alias.asname in (None, 'office_preview') for alias in node.names) for node in tree.body))
