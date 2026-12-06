import http.client
import itertools
import json
from pathlib import Path
import random
import threading
import unittest
from http.server import ThreadingHTTPServer
import motor_inferencia as m
import app


def analyze(premises, conclusion, **extra):
    return m.analyze(dict(premises=premises, conclusion=conclusion, **extra))


class InferenceTests(unittest.TestCase):
    def test_standard_rules(self):
        cases = [(["p -> q", "p"], "q", "Modus ponens"),
                 (["p -> q", "~q"], "~p", "Modus tollens"),
                 (["p -> q", "q -> r"], "p -> r", "Silogismo hipotético"),
                 (["p | q", "~p"], "q", "Silogismo disyuntivo"),
                 (["p", "q"], "p & q", "Conjunción"),
                 (["p & q"], "p", "Simplificación"),
                 (["p"], "p | q", "Adición"),
                 (["~~p"], "p", "Doble negación"),
                 (["p"], "p", "Reiteración")]
        for premises, conclusion, rule in cases:
            for order in [premises, list(reversed(premises))]:
                with self.subTest(premises=order, conclusion=conclusion):
                    result = analyze(order, conclusion)
                    self.assertTrue(result["valid"])
                    self.assertTrue(result["consistent"])
                    self.assertEqual(result["rule"], rule)
                    self.assertEqual(result["counterexample_count"], 0)

    def test_fallacies_and_witnesses(self):
        cases = [(["p -> q", "q"], "p", "Afirmación del consecuente"),
                 (["p -> q", "~p"], "~q", "Negación del antecedente")]
        for premises, conclusion, name in cases:
            result = analyze(premises, conclusion)
            self.assertFalse(result["valid"])
            self.assertEqual(result["rule"], name)
            self.assertTrue(all(result["counterexample"]["premises"]))
            self.assertFalse(result["counterexample"]["conclusion"])

    def test_inconsistent_premises(self):
        result = analyze(["p", "~p"], "q")
        self.assertTrue(result["valid"])
        self.assertFalse(result["consistent"])
        self.assertEqual(result["model_count"], 0)
        self.assertIsNone(result["counterexample"])

    def test_truth_functions(self):
        for p, q in itertools.product([True, False], repeat=2):
            values = {"p": p, "q": q}
            expected = {"p & q": p and q, "p | q": p or q, "p ^ q": p != q,
                        "p -> q": not p or q, "p <-> q": p == q, "~p": not p}
            for text, value in expected.items():
                with self.subTest(values=values, text=text):
                    node = m.Parser(m.tokenize(text, m.DEFAULTS)).parse()
                    self.assertEqual(m.evaluate(node, values), value)

    def test_exclusive_is_not_inclusive(self):
        self.assertTrue(analyze(["p ^ q", "p"], "~q")["valid"])
        self.assertFalse(analyze(["p | q", "p"], "~q")["valid"])

    def test_triangle_xor_notation(self):
        for spelling in ("△", "Δ", "⊕", "^", "xor"):
            with self.subTest(spelling=spelling):
                result = analyze([f"p {spelling} q"], "p | q")
                self.assertTrue(result["valid"])
                self.assertEqual(result["premises"], ["(p △ q)"])
                self.assertEqual([row["premises"][0] for row in result["rows"]],
                                 [False, True, True, False])
        natural = analyze(["estudio o apruebo, pero no ambos"], "estudio o apruebo", mode="natural")
        self.assertEqual(natural["premises"], ["(p △ q)"])
        self.assertTrue(natural["valid"])
        for sign in ("△", "Δ"):
            atoms = dict(m.DEFAULTS, p=f"estudio {sign} apruebo")
            self.assertIn("error", analyze(["p"], "p", atoms=atoms))

    def test_general_semantic_consequence(self):
        result = analyze(["p -> q", "q -> r", "p"], "r")
        self.assertTrue(result["valid"])
        self.assertIsNone(result["rule"])
        self.assertEqual(len(result["rows"]), 8)
        self.assertEqual(result["model_count"], 1)

    def test_valid_specialization_not_labelled_fallacy(self):
        result = analyze(["(p | ~p) -> q", "q"], "p | ~p")
        self.assertTrue(result["valid"])
        self.assertIsNone(result["rule"])

    def test_six_variables(self):
        result = analyze(["p | q", "r | s", "t | u"], "p | ~p")
        self.assertTrue(result["valid"])
        self.assertEqual(result["variables"], list("pqrstu"))
        self.assertEqual(len(result["rows"]), 64)

    def test_natural_argument(self):
        result = analyze(["si estudio, entonces apruebo", "estudio"], "apruebo", mode="natural")
        self.assertTrue(result["valid"])
        self.assertEqual(result["rule"], "Modus ponens")
        self.assertEqual(result["premises"], ["(p → q)", "p"])
        result = analyze(["estudio o apruebo, pero no ambos", "estudio"], "no apruebo", mode="natural")
        self.assertTrue(result["valid"])

    def test_conditional_direction(self):
        self.assertTrue(analyze(["estudio solo si apruebo", "estudio"], "apruebo", mode="natural")["valid"])
        self.assertTrue(analyze(["estudio si apruebo", "apruebo"], "estudio", mode="natural")["valid"])
        self.assertFalse(analyze(["estudio si apruebo", "estudio"], "apruebo", mode="natural")["valid"])

    def test_errors_identify_expression(self):
        self.assertIn("Premisa 2", analyze(["p", "q &"], "q")["error"])
        self.assertIn("Conclusión", analyze(["p"], "")["error"])
        for payload in [None, {}, {"premises": [], "conclusion": "p"},
                        {"premises": ["p"] * 9, "conclusion": "q"},
                        {"premises": [False], "conclusion": "q"},
                        {"premises": ["__import__('os')"], "conclusion": "q"}]:
            with self.subTest(payload=payload):
                self.assertIn("error", m.analyze(payload))

    def test_canonical_roundtrips(self):
        rng = random.Random(2026)
        def tree(depth):
            if depth == 0 or rng.random() < .3:
                return m.Node(rng.choice(m.LETTERS))
            op = rng.choice(list(m.NAMES))
            return m.Node(op, tree(depth - 1), None if op == "¬" else tree(depth - 1))
        for _ in range(150):
            original = tree(3)
            symbolic = m.Parser(m.tokenize(m.symbolic(original), m.DEFAULTS)).parse()
            natural = m.Parser(m.tokenize(m.sentence(original, m.DEFAULTS), m.DEFAULTS, True)).parse()
            self.assertEqual(symbolic, original)
            self.assertEqual(natural, original)

    def test_browser_and_local_share_engine(self):
        root = Path(__file__).resolve().parent.parent
        self.assertEqual((root / "motor_inferencia.py").read_bytes(), (root / "dist/motor_inferencia.py").read_bytes())


class QuietHandler(app.Handler):
    def log_message(self, *_):
        pass


class HttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), QuietHandler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def request(self, method, path, body=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=5)
        try:
            conn.request(method, path, body, {"Content-Type": "application/json"})
            response = conn.getresponse()
            return response.status, response.read()
        finally:
            conn.close()

    def test_local_runtime(self):
        status, body = self.request("GET", "/runtime.json")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body), {"engine": "server"})

    def test_api_semantics_and_error(self):
        for premises, conclusion, expected in [(["p -> q", "p"], "q", True), (["p -> q", "q"], "p", False)]:
            status, body = self.request("POST", "/api/analyze", json.dumps(dict(premises=premises, conclusion=conclusion)))
            self.assertEqual(status, 200)
            self.assertEqual(json.loads(body)["valid"], expected)
        self.assertEqual(self.request("POST", "/api/analyze", "not-json")[0], 400)

    def test_static_assets_and_path_limits(self):
        for path in ["/", "/app.js", "/style.css", "/motor_inferencia.py", "/favicon.svg"]:
            self.assertEqual(self.request("GET", path)[0], 200)
        for path in ["/../app.py", "/%2e%2e/app.py", "/missing"]:
            self.assertEqual(self.request("GET", path)[0], 404)


if __name__ == "__main__":
    unittest.main()
