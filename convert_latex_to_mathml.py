import json
import re
import sys
from latex2mathml.converter import convert as latex_to_mathml

_HEX_ENTITY_MAP = {
    "&#x0003D;": "=", "&#x0002B;": "+", "&#x02212;": "\u2212",
    "&#x0003C;": "<", "&#x0003E;": ">",
    "&#x00028;": "(", "&#x00029;": ")",
    "&#x0005B;": "[", "&#x0005D;": "]",
    "&#x0007B;": "{", "&#x0007D;": "}",
    "&#x0007C;": "|",
    "&#x0222B;": "\u222B", "&#x0222C;": "\u222C", "&#x0222D;": "\u222D",
    "&#x0222E;": "\u222E",
    "&#x02211;": "\u2211", "&#x0220F;": "\u220F",
    "&#x0221E;": "\u221E", "&#x02264;": "\u2264", "&#x02265;": "\u2265",
    "&#x02260;": "\u2260", "&#x02248;": "\u2248",
    "&#x003B1;": "\u03B1", "&#x003B2;": "\u03B2", "&#x003B3;": "\u03B3",
    "&#x003B4;": "\u03B4", "&#x003B5;": "\u03B5", "&#x003B8;": "\u03B8",
    "&#x003BB;": "\u03BB", "&#x003BC;": "\u03BC", "&#x003C0;": "\u03C0",
    "&#x003C3;": "\u03C3", "&#x003C6;": "\u03C6", "&#x003C9;": "\u03C9",
    "&#x02207;": "\u2207", "&#x02202;": "\u2202",
    "&#x0221A;": "\u221A",
    "&#x000B1;": "\u00B1",  # ±
    "&#x000D7;": "\u00D7",  # ×
    "&#x000F7;": "\u00F7",  # ÷
    "&#x02026;": "\u2026",  # …
    "&#x02192;": "\u2192",  # →
    "&#x02190;": "\u2190",  # ←
    "&#x021D2;": "\u21D2",  # ⇒
    "&#x02203;": "\u2203",  # ∃
    "&#x02200;": "\u2200",  # ∀
    "&#x02208;": "\u2208",  # ∈
    "&#x02282;": "\u2282",  # ⊂
    "&#x02229;": "\u2229",  # ∩
    "&#x0222A;": "\u222A",  # ∪
    "&#x000A0;": "\u00A0",
    "&#x0005E;": "^",      # hat (circumflex)
    "&#x0007E;": "~",      # tilde
    "&#x000AF;": "\u00AF", # macron (bar)
    "&#x002D9;": "\u02D9", # dot above
    "&#x02220;": "\u2220", # angle
    "&#x022C5;": "\u22C5", # dot operator
    "&#x02297;": "\u2297", # tensor product
    "&#x02295;": "\u2295", # direct sum
    "&#x02261;": "\u2261", # identical to
    "&#x02243;": "\u2243", # asymptotically equal
    "&#x021D4;": "\u21D4", # ⇔
    "&#x02205;": "\u2205", # empty set
}

def postprocess_mathml(mathml: str, is_display: bool) -> str:
    for entity, char in _HEX_ENTITY_MAP.items():
        if entity in mathml:
            mathml = mathml.replace(entity, char)

    if '<mtable>' in mathml:
        _MATRIX_PATTERN = re.compile(
            r'<mo>([(\[{|])</mo>\s*(<mtable[^>]*>.*?</mtable>)\s*<mo>([)\]}|])</mo>',
            re.DOTALL
        )
        _matrix_match = _MATRIX_PATTERN.search(mathml)
        if _matrix_match:
            left_delim = _matrix_match.group(1)
            table_content = _matrix_match.group(2)
            right_delim = _matrix_match.group(3)
            if 'columnspacing=' not in table_content:
                table_content = table_content.replace('<mtable', '<mtable columnspacing="1em" rowspacing="0.5em"', 1)
            replacement = f'<mfenced open="{left_delim}" close="{right_delim}">{table_content}</mfenced>'
            mathml = mathml[:_matrix_match.start()] + replacement + mathml[_matrix_match.end():]

    if is_display:
        _INTEGRAL_OPS = ('\u222B', '\u222C', '\u222D', '\u222E')
        _SUMPRODUCT_OPS = ('\u2211', '\u220F')

        for op_char in _INTEGRAL_OPS:
            _pattern = (
                r'<msubsup>\s*<mo>' + re.escape(op_char) + r'</mo>'
                r'\s*(<mrow>.*?</mrow>)\s*(<mrow>.*?</mrow>)\s*</msubsup>'
            )
            _match = re.search(_pattern, mathml, re.DOTALL)
            if _match:
                old = _match.group(0)
                lower = _match.group(1)
                upper = _match.group(2)
                new = f'<munderover><mo>{op_char}</mo>{lower}{upper}</munderover>'
                mathml = mathml.replace(old, new, 1)

        for op_char in _SUMPRODUCT_OPS:
            _pattern = (
                r'<msubsup>\s*<mo>' + re.escape(op_char) + r'</mo>'
                r'\s*(<mrow>.*?</mrow>)\s*(<mrow>.*?</mrow>)\s*</msubsup>'
            )
            _match = re.search(_pattern, mathml, re.DOTALL)
            if _match:
                old = _match.group(0)
                lower = _match.group(1)
                upper = _match.group(2)
                new = f'<munderover><mo>{op_char}</mo>{lower}{upper}</munderover>'
                mathml = mathml.replace(old, new, 1)

    mathml = re.sub(r'<mi>\s*(?:&amp;|&)\s*</mi>', '', mathml)
    mathml = mathml.replace('<mo stretchy="false">^</mo>', '<mo>&#x0302;</mo>')
    mathml = re.sub(
        r'<msub>(\s*<mo>lim</mo>)(.*?)</msub>',
        r'<munder>\1\2</munder>',
        mathml, flags=re.DOTALL,
    )

    return mathml

def convert_latex_to_mathml(html: str) -> str:
    if not html:
        return html

    latex_patterns = [
        (r'\$\$([^$]+)\$\$', True),
        (r'\\\[([^\]]+)\\\]', True),
        (r'\\\(([^)]+)\\\)', False),
        (r'(?<!\$)\$(?!\$)([^$]+)\$(?!\$)', False),
    ]

    _MATRIX_ENVS = ('pmatrix', 'bmatrix', 'vmatrix', 'Vmatrix', 'matrix', 'Bmatrix',
                     'smallmatrix', 'cases', 'array')

    for pattern, is_display in latex_patterns:
        def _replace_match(match, _is_display=is_display):
            raw_latex = match.group(1).strip()
            
            _TWO_BS = chr(92) + chr(92)
            _CR_SEP = chr(92) + 'cr '
            for env in _MATRIX_ENVS:
                begin_tag = chr(92) + 'begin{' + env + '}'
                end_tag = chr(92) + 'end{' + env + '}'
                bi = raw_latex.find(begin_tag)
                ei = raw_latex.find(end_tag)
                if bi >= 0 and ei > bi:
                    body_start = bi + len(begin_tag)
                    body = raw_latex[body_start:ei]
                    body = body.replace(_TWO_BS, _CR_SEP)
                    body = re.sub(r'<br\s*/?\s*>', lambda _: _CR_SEP, body)
                    raw_latex = raw_latex[:body_start] + body + raw_latex[ei:]

            try:
                mathml = latex_to_mathml(raw_latex)
                mathml = postprocess_mathml(mathml, _is_display)
                
                if 'xmlns=' not in mathml:
                    mathml = mathml.replace('<math', '<math xmlns="http://www.w3.org/1998/Math/MathML"', 1)
                
                if _is_display:
                    mathml = re.sub(r'display="[^"]*"', '', mathml, count=1)
                    mathml = mathml.replace('<math', '<math display="block"', 1)
                    mathml = re.sub(r'(<math[^>]*>)(.*)(</math>)', r'\1<mstyle displaystyle="true">\2</mstyle>\3', mathml, count=1, flags=re.DOTALL)
                else:
                    if 'display=' not in mathml:
                        mathml = mathml.replace('<math', '<math display="inline"', 1)
                    if 'displaystyle' not in mathml:
                        mathml = re.sub(r'(<math[^>]*>)(.*)(</math>)', r'\1<mstyle displaystyle="true">\2</mstyle>\3', mathml, count=1, flags=re.DOTALL)
                
                return mathml
            except Exception as e:
                # Fallback to original match if it fails
                return match.group(0)

        html = re.sub(pattern, lambda m: _replace_match(m, is_display), html)
        
    return html

def main(input_file, output_file):
    print(f"Reading {input_file} ...")
    with open(input_file, 'r', encoding='utf-8') as f:
        data = json.load(f)

    print(f"Loaded {len(data)} records.")

    for i, item in enumerate(data):
        if 'scq' in item:
            if 'question' in item['scq'] and item['scq']['question']:
                item['scq']['question'] = convert_latex_to_mathml(item['scq']['question'])
            if 'solution' in item['scq'] and item['scq']['solution']:
                item['scq']['solution'] = convert_latex_to_mathml(item['scq']['solution'])

        if (i + 1) % 1000 == 0:
            print(f"Processed {i + 1} records...")

    print(f"Saving to {output_file} ...")
    with open(output_file, 'w', encoding='utf-8') as f:
        # Save as JSONL
        for item in data:
            f.write(json.dumps(item, ensure_ascii=False) + '\n')

    print("Success! Created", output_file)

if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python convert_script.py <input.jsonl> <output.jsonl>")
        sys.exit(1)
    
    main(sys.argv[1], sys.argv[2])
