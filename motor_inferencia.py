"""Inferencia proposicional mediante tablas de verdad, sin eval ni servicios externos."""
import itertools
import json
import re
from dataclasses import dataclass

LETTERS = tuple("pqrstu")
DEFAULTS = dict(zip(LETTERS, ["estudio", "apruebo", "celebro", "trabajo", "descanso", "viajo"]))
NAMES = {"¬": "Negación", "∧": "Conjunción", "∨": "Disyunción inclusiva",
         "⊕": "Disyunción exclusiva", "→": "Condicional", "↔": "Bicondicional"}
WORDS = {
    "¬": ["no es cierto que", "no es verdad que", "es falso que", "no"],
    "∧": ["y además", "y también", "además de que", "así como", "sin embargo", "no obstante", "aunque", "además", "pero", "y", "e"],
    "∨": ["o bien", "o", "u"], "⊕": ["o exclusivo", "xor"],
    "→": ["solo si", "sólo si", "implica que", "implica"],
    "↔": ["si y solo si", "si y sólo si", "cuando y solo cuando", "es equivalente a que", "equivale a que", "es equivalente a", "equivale a"],
    "IF": ["siempre que", "con tal de que", "con tal que", "si"], "THEN": ["entonces"],
    "EXCLUSIVE": ["pero no ambos a la vez", "pero no ambas a la vez", "pero no ambos", "pero no ambas", "pero no los dos", "pero no a la vez"],
}
SYMBOLS = [("<->", "↔"), ("->", "→"), ("△", "⊕"), ("δ", "⊕"), ("xor", "⊕"), ("~", "¬"), ("!", "¬"),
           ("&", "∧"), ("|", "∨"), ("^", "⊕")] + [(s, s) for s in "¬∧∨⊕→↔pqrstu"]


class InputError(ValueError):
    pass


@dataclass(frozen=True)
class Node:
    op: str
    left: object = None
    right: object = None


def normalize(text):
    return " ".join(text.casefold().split())


def tokenize(text, atoms, natural=False):
    if not isinstance(text, str) or not text.strip():
        raise InputError("Escribe una expresión.")
    if len(text) > 400:
        raise InputError("Usa hasta 400 caracteres por expresión.")
    text = normalize(text).rstrip(".").strip()
    choices = list(SYMBOLS)
    if natural:
        words = sorted([(phrase, op) for op, phrases in WORDS.items() for phrase in phrases],
                       key=lambda pair: len(pair[0]), reverse=True)
        definitions = sorted([(normalize(v), k) for k, v in atoms.items()],
                             key=lambda pair: len(pair[0]), reverse=True)
        choices = definitions + words + choices
    result, pos = [], 0
    while pos < len(text):
        char = text[pos]
        if char.isspace():
            pos += 1
            continue
        if char in "()" or (natural and char == ","):
            result.append(char)
            pos += 1
            continue
        for spelling, op in choices:
            end = pos + len(spelling)
            if text.startswith(spelling, pos):
                if spelling[-1].isalnum() and end < len(text) and (text[end].isalnum() or text[end] == "_"):
                    continue
                result.append(op)
                pos = end
                break
        else:
            raise InputError(f"No reconozco «{text[pos:pos + 28]}». Usa p, q, r, s, t, u y los conectores admitidos.")
    if natural:
        separators = set(NAMES) | {"IF", "THEN", "EXCLUSIVE"}
        result = [token for i, token in enumerate(result) if token != "," or not (
            (i and result[i - 1] in separators) or (i + 1 < len(result) and result[i + 1] in separators))]
    if len(result) > 100:
        raise InputError("La expresión es demasiado larga. Usa hasta 100 elementos.")
    return result


class Parser:
    def __init__(self, tokens):
        self.tokens, self.pos = tokens, 0

    def accept(self, token):
        if self.pos < len(self.tokens) and self.tokens[self.pos] == token:
            self.pos += 1
            return True
        return False

    def parse(self):
        node = self.iff()
        if self.pos != len(self.tokens):
            raise InputError("Sobran elementos o falta un conector. Revisa los paréntesis.")
        return node

    def iff(self):
        node = self.implication()
        while self.accept("↔"):
            node = Node("↔", node, self.implication())
        return node

    def implication(self):
        if self.accept("IF"):
            antecedent = self.iff()
            if not (self.accept("THEN") or self.accept(",")):
                raise InputError("Falta «entonces» o una coma antes de la consecuencia.")
            return Node("→", antecedent, self.implication())
        node = self.disjunction()
        if self.accept("→"):
            return Node("→", node, self.implication())
        if self.accept("IF"):
            return Node("→", self.implication(), node)
        return node

    def disjunction(self):
        node, count = self.conjunction(), 0
        while self.pos < len(self.tokens) and self.tokens[self.pos] in ("∨", "⊕"):
            op = self.tokens[self.pos]
            self.pos += 1
            node = Node(op, node, self.conjunction())
            count += 1
        if self.accept("EXCLUSIVE"):
            if node.op != "∨" or count != 1:
                raise InputError("«Pero no ambos» requiere dos alternativas. Agrupa con paréntesis.")
            node = Node("⊕", node.left, node.right)
        return node

    def conjunction(self):
        node = self.unary()
        while self.accept("∧"):
            node = Node("∧", node, self.unary())
        return node

    def unary(self):
        if self.accept("¬"):
            return Node("¬", self.unary())
        if self.accept("("):
            node = self.iff()
            if not self.accept(")"):
                raise InputError("Falta un paréntesis de cierre.")
            return node
        for letter in LETTERS:
            if self.accept(letter):
                return Node(letter)
        raise InputError("Falta una proposición. Revisa conectores y paréntesis.")


def symbolic(node):
    if node.op in LETTERS:
        return node.op
    if node.op == "¬":
        return "¬" + symbolic(node.left)
    operator = "△" if node.op == "⊕" else node.op
    return f"({symbolic(node.left)} {operator} {symbolic(node.right)})"


def sentence(node, atoms):
    if node.op in LETTERS:
        return atoms[node.op]
    left = sentence(node.left, atoms)
    if node.op == "¬":
        return f"no ({left})"
    right = sentence(node.right, atoms)
    if node.op == "→":
        return f"(si {left} entonces {right})"
    if node.op == "⊕":
        return f"({left} o {right}, pero no ambos)"
    return f"({left} { {'∧': 'y', '∨': 'o', '↔': 'si y solo si'}[node.op]} {right})"


def evaluate(node, values):
    if node.op in LETTERS:
        return values[node.op]
    left = evaluate(node.left, values)
    if node.op == "¬":
        return not left
    right = evaluate(node.right, values)
    return {"∧": left and right, "∨": left or right, "⊕": left != right,
            "→": not left or right, "↔": left == right}[node.op]


def named_rule(premises, conclusion):
    neg = lambda value: Node("¬", value)
    if len(premises) == 1:
        p = premises[0]
        if conclusion == p:
            return "Reiteración", "La conclusión reproduce una de las premisas."
        if p.op == "∧" and conclusion in (p.left, p.right):
            return "Simplificación", "De una conjunción verdadera puedes obtener cualquiera de sus componentes."
        if conclusion.op == "∨" and p in (conclusion.left, conclusion.right):
            return "Adición", "De una proposición puedes inferir una disyunción inclusiva que la contenga."
        if (p == neg(neg(conclusion))) or (conclusion == neg(neg(p))):
            return "Doble negación", "Una proposición y su doble negación son equivalentes."
    if len(premises) == 2:
        a, b = premises
        if conclusion.op == "∧" and (conclusion.left, conclusion.right) in ((a, b), (b, a)):
            return "Conjunción", "De dos premisas puedes inferir su conjunción."
        for a, b in ((a, b), (b, a)):
            if a.op == "→":
                if b == a.left and conclusion == a.right:
                    return "Modus ponens", "Se afirma el antecedente de una condicional; se obtiene su consecuente."
                if b == neg(a.right) and conclusion == neg(a.left):
                    return "Modus tollens", "Se niega el consecuente de una condicional; se obtiene la negación del antecedente."
                if b.op == "→" and a.right == b.left and conclusion == Node("→", a.left, b.right):
                    return "Silogismo hipotético", "Las dos condicionales forman una cadena entre el primer antecedente y el último consecuente."
                if b == a.right and conclusion == a.left:
                    return "Afirmación del consecuente", "Afirmar el consecuente no basta para afirmar el antecedente. Este esquema no garantiza validez."
                if b == neg(a.left) and conclusion == neg(a.right):
                    return "Negación del antecedente", "Negar el antecedente no basta para negar el consecuente. Este esquema no garantiza validez."
            if a.op == "∨" and ((b == neg(a.left) and conclusion == a.right)
                                 or (b == neg(a.right) and conclusion == a.left)):
                return "Silogismo disyuntivo", "Al descartar una alternativa de una disyunción inclusiva, se obtiene la otra."
    return None, None


def analyze(payload):
    try:
        if not isinstance(payload, dict):
            raise InputError("La solicitud no es válida.")
        premises = payload.get("premises")
        if not isinstance(premises, list) or not 1 <= len(premises) <= 8:
            raise InputError("Introduce entre 1 y 8 premisas.")
        mode = payload.get("mode", "symbolic")
        if mode not in ("symbolic", "natural"):
            raise InputError("Selecciona un modo de entrada válido.")
        atoms = payload.get("atoms", DEFAULTS)
        if (not isinstance(atoms, dict) or set(atoms) != set(LETTERS)
                or any(not isinstance(v, str) or not v.strip() or len(v) > 100 for v in atoms.values())):
            raise InputError("Completa las definiciones de p, q, r, s, t y u (hasta 100 caracteres).")
        atoms = {key: " ".join(value.split()) for key, value in atoms.items()}
        if len({normalize(value) for value in atoms.values()}) != len(atoms):
            raise InputError("Cada letra debe tener una definición diferente.")
        reserved = {phrase for phrases in WORDS.values() for phrase in phrases}
        if any(normalize(value) in reserved or re.search(r"[(),.;:¬∧∨⊕△Δδ→↔~!&|<>^]", value) for value in atoms.values()):
            raise InputError("Define proposiciones simples, sin signos lógicos ni conectores aislados.")
        parsed = []
        for index, text in enumerate(premises + [payload.get("conclusion")]):
            label = f"Premisa {index + 1}" if index < len(premises) else "Conclusión"
            try:
                parsed.append(Parser(tokenize(text, atoms, mode == "natural")).parse())
            except InputError as exc:
                raise InputError(f"{label}: {exc}") from exc
        ps, conclusion = parsed[:-1], parsed[-1]
        variables = sorted(set(re.findall(r"[p-u]", " ".join(symbolic(node) for node in parsed))))
        rows = []
        for combination in itertools.product((True, False), repeat=len(variables)):
            values = dict(zip(variables, combination))
            p_values = [evaluate(node, values) for node in ps]
            c_value = evaluate(conclusion, values)
            model = all(p_values)
            rows.append({"values": values, "premises": p_values, "conclusion": c_value,
                         "model": model, "counterexample": model and not c_value})
        counterexamples = [row for row in rows if row["counterexample"]]
        models = sum(row["model"] for row in rows)
        rule, rule_explanation = named_rule(ps, conclusion)
        if not counterexamples and rule in ("Afirmación del consecuente", "Negación del antecedente"):
            rule, rule_explanation = None, None
        return {"valid": not counterexamples, "consistent": models > 0, "model_count": models,
                "counterexample_count": len(counterexamples), "counterexample": counterexamples[0] if counterexamples else None,
                "variables": variables, "atoms": atoms, "rows": rows,
                "premises": [symbolic(node) for node in ps], "conclusion": symbolic(conclusion),
                "sentences": [sentence(node, atoms) for node in parsed],
                "rule": rule, "rule_explanation": rule_explanation,
                "criterion": "No debe existir una combinación en la que todas las premisas sean verdaderas y la conclusión sea falsa."}
    except InputError as exc:
        return {"error": str(exc)}


def analyze_json(text):
    try:
        payload = json.loads(text)
    except (ValueError, TypeError):
        return json.dumps({"error": "Solicitud JSON inválida."})
    return json.dumps(analyze(payload), ensure_ascii=False)
