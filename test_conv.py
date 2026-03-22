import sys
sys.path.append('/Users/jaipreethtiruvaipati/Desktop/latex_to_mathml')
from convert_latex_to_mathml import convert_latex_to_mathml

test_str = "A \\cap \\phi = \\phi"
print("Result for ocr_latex:")
print(convert_latex_to_mathml("\\(" + test_str + "\\)"))

test_html = "<h3>\\( A \\cap \\phi = \\phi \\)</h3>"
print("\nResult for ocr_text:")
print(convert_latex_to_mathml(test_html))

