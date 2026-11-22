"""Hill cipher with column vectors and exact integer matrix arithmetic."""
import random

from core.mathx import gcd, mod_inverse
from core.text import extract_letters, rebuild, to_char
from core.types import TRACE_LIMIT, CipherModule, CipherResult, InvalidKey, Step


def determinant(matrix):
    if len(matrix) == 1:
        return matrix[0][0]
    return sum((-1) ** j * value * determinant(minor(matrix, 0, j))
               for j, value in enumerate(matrix[0]))


def minor(matrix, row, column):
    return [[value for j, value in enumerate(values) if j != column]
            for i, values in enumerate(matrix) if i != row]


def cofactors(matrix):
    return [[(-1) ** (i + j) * determinant(minor(matrix, i, j))
             for j in range(len(matrix))] for i in range(len(matrix))]


def inverse_matrix(matrix):
    """Use det(K)^-1 adj(K), valid over Z/26Z without floating point."""
    inverse_det = mod_inverse(determinant(matrix), 26)
    if inverse_det is None:
        raise InvalidKey("The determinant has no inverse modulo 26.")
    cofactor_matrix = cofactors(matrix)
    return [[inverse_det * cofactor_matrix[j][i] % 26
             for j in range(len(matrix))] for i in range(len(matrix))]


def matrix_text(matrix):
    return "; ".join("[" + ", ".join(map(str, row)) + "]" for row in matrix)


class Hill(CipherModule):
    id = "hill"
    name = "Hill Cipher"
    summary = "Encrypt blocks of letters using an invertible 2×2 or 3×3 matrix modulo 26."

    def validate_key(self, raw):
        if (not isinstance(raw, list) or len(raw) not in (2, 3)
                or any(not isinstance(row, list) or len(row) != len(raw) for row in raw)):
            raise InvalidKey("Use a 2×2 or 3×3 integer matrix as a list of lists.")
        if any(type(value) is not int for row in raw for value in row):
            raise InvalidKey("Every matrix entry must be a whole number (not a blank, decimal, or boolean).")
        key = [[value % 26 for value in row] for row in raw]
        det = determinant(key)
        common = gcd(det % 26, 26)
        if common != 1:
            raise InvalidKey(f"det(K) = {det}, det(K) mod 26 = {det % 26}; "
                             f"gcd({det % 26}, 26) = {common}. The determinant must be "
                             "coprime with 26; this matrix has no inverse and cannot be used.")
        return key

    def random_key(self):
        size = random.choice((2, 3))
        while True:
            key = [[random.randrange(26) for _ in range(size)] for _ in range(size)]
            if gcd(determinant(key), 26) == 1:
                return key

    def details(self, key):
        det = determinant(key)
        return {"matrix": key, "size": len(key), "determinant": det,
                "determinant_mod_26": det % 26,
                "determinant_inverse": mod_inverse(det, 26),
                "inverse": inverse_matrix(key)}

    def _prepare_steps(self, key):
        steps = []

        def add(title, explanation, source, output, formula, state):
            steps.append(Step(len(steps), title, explanation, source, output, formula, state))

        det = determinant(key)
        reduced = det % 26
        inverse_det = mod_inverse(reduced, 26)
        cofactor_matrix = cofactors(key)
        adjugate = [list(row) for row in zip(*cofactor_matrix)]
        inverse = inverse_matrix(key)
        if len(key) == 2:
            a, b = key[0]
            c, d = key[1]
            det_formula = f"det(K) = {a} × {d} - {b} × {c} = {det}"
        else:
            terms = [f"{key[0][j]} × ({determinant(minor(key, 0, j))})" for j in range(3)]
            det_formula = f"det(K) = {terms[0]} - {terms[1]} + {terms[2]} = {det}"
        add("Compute the determinant", "Expand along the first row using signed minors.",
            matrix_text(key), str(det), det_formula, {"matrix": key, "determinant": det})
        add("Reduce the determinant modulo 26", "Only the remainder matters in our 26-letter alphabet.",
            str(det), str(reduced), f"{det} mod 26 = {reduced}", {"determinant_mod_26": reduced})
        add("Invert the determinant", "A determinant coprime with 26 has a modular inverse. Multiply by it to undo the determinant.",
            str(reduced), str(inverse_det), f"gcd({reduced}, 26) = 1; {reduced} × {inverse_det} mod 26 = 1",
            {"determinant_mod_26": reduced, "determinant_inverse": inverse_det})
        add("Build the cofactor matrix", "Delete each entry's row and column, take that minor's determinant, then apply the alternating sign.",
            matrix_text(key), matrix_text(cofactor_matrix), "C[i,j] = (-1)^(i+j) det(minor(K,i,j))",
            {"matrix": key, "cofactors": cofactor_matrix})
        add("Transpose to get the adjugate", "Exchange rows and columns of the cofactor matrix.",
            matrix_text(cofactor_matrix), matrix_text(adjugate), "adj(K) = transpose(C)",
            {"cofactors": cofactor_matrix, "adjugate": adjugate})
        add("Compute the inverse matrix", "Multiply each adjugate entry by the determinant's inverse and reduce modulo 26.",
            matrix_text(adjugate), matrix_text(inverse), f"K^-1 = {inverse_det} × adj(K) mod 26",
            {"adjugate": adjugate, "determinant_inverse": inverse_det, "inverse": inverse})
        return steps, inverse

    def _run(self, text, key, decrypt=False):
        steps, inverse = self._prepare_steps(key)
        matrix = inverse if decrypt else key
        letters, template = extract_letters(text)
        size = len(key)
        padding = (-len(letters)) % size
        padded = letters + [23] * padding
        steps.append(Step(len(steps), "Prepare letter blocks",
                          "Use A=0 through Z=25 and column vectors. Append X to complete the last block; decryption retains all padding.",
                          text, "".join(map(to_char, padded)),
                          f"{len(letters)} letters + {padding} padding X; block size = {size}",
                          {"block_size": size, "padding_count": padding, "matrix": matrix}))
        out = []
        # Trace only complete blocks within the first TRACE_LIMIT letters.
        trace_end = TRACE_LIMIT - TRACE_LIMIT % size
        for offset in range(0, len(padded), size):
            vector = padded[offset:offset + size]
            product = [sum(a * b for a, b in zip(row, vector)) for row in matrix]
            reduced = [value % 26 for value in product]
            out.extend(reduced)
            if offset >= trace_end:
                continue
            block = offset // size + 1
            source = "".join(map(to_char, vector))
            result = "".join(map(to_char, reduced))
            steps.append(Step(len(steps), f"Block {block}: letters to column vector",
                              "Replace each letter by its alphabet number, keeping the order from top to bottom.",
                              source, str(vector), "A=0, B=1, …, Z=25",
                              {"block": block, "vector": [[n] for n in vector]}))
            equations = "; ".join(" + ".join(f"{a} × {b}" for a, b in zip(row, vector)) + f" = {total}"
                                  for row, total in zip(matrix, product))
            steps.append(Step(len(steps), f"Block {block}: matrix × vector",
                              "For each output row, multiply corresponding entries and add the products.",
                              str(vector), str(product), equations,
                              {"matrix": matrix, "vector": [[n] for n in vector], "product": product}))
            steps.append(Step(len(steps), f"Block {block}: reduce modulo 26",
                              "Take each remainder modulo 26 to return to alphabet numbers.",
                              str(product), str(reduced), "; ".join(f"{a} mod 26 = {b}" for a, b in zip(product, reduced)),
                              {"product": product, "reduced": reduced}))
            steps.append(Step(len(steps), f"Block {block}: numbers to letters",
                              "Convert the reduced numbers back to letters. These form the next output block.",
                              str(reduced), result, "; ".join(f"{n} → {to_char(n)}" for n in reduced),
                              {"reduced": reduced}, quizzable=True))
        output = rebuild(template, out)
        if len(padded) > trace_end:
            steps.append(Step(len(steps), "Trace limit reached",
                              "The remaining blocks were computed using the same operations. The output contains the entire message.",
                              str(len(padded)), str(len(out)), state={"traced_letters": trace_end}))
        return CipherResult(output, steps)

    def encrypt(self, text, key):
        return self._run(text, key)

    def decrypt(self, text, key):
        return self._run(text, key, decrypt=True)


module = Hill()
