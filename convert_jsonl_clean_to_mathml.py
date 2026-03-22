import json
import sys
import os

sys.path.append('/Users/jaipreethtiruvaipati/Desktop/latex_to_mathml')
from convert_latex_to_mathml import convert_latex_to_mathml

def main(input_file, output_file):
    print(f"Reading {input_file} ...")
    with open(input_file, 'r', encoding='utf-8') as f_in, \
         open(output_file, 'w', encoding='utf-8') as f_out:
        
        count = 0
        for line in f_in:
            if not line.strip(): continue
            item = json.loads(line)
            
            if 'ocr_fields' in item:
                for field_name, field_data in item['ocr_fields'].items():
                    if isinstance(field_data, dict):
                        # Convert ocr_text holding \( ... \) or $$ ... $$
                        if 'ocr_text' in field_data and field_data['ocr_text']:
                            field_data['ocr_text'] = convert_latex_to_mathml(field_data['ocr_text'])
                        
                        # Convert ocr_latex holding raw latex to MathML
                        if 'ocr_latex' in field_data and field_data['ocr_latex']:
                            raw_latex = field_data['ocr_latex']
                            # Add inline delimiters if no existing delimiters
                            if not raw_latex.strip().startswith('\\(') and not raw_latex.strip().startswith('$$'):
                                raw_latex = '\\(' + raw_latex + '\\)'
                            
                            mathml_result = convert_latex_to_mathml(raw_latex)
                            field_data['mathml'] = mathml_result
                            del field_data['ocr_latex']
            
            f_out.write(json.dumps(item, ensure_ascii=False) + '\n')
            count += 1
            if count % 1000 == 0:
                print(f"Processed {count} records...")
                
    print(f"Done! Output saved to {output_file}")

if __name__ == '__main__':
    if len(sys.argv) != 3:
        input_file = '/Users/jaipreethtiruvaipati/Desktop/latex_to_mathml/clean_jsonl_orignal_final.jsonl'
        output_file = '/Users/jaipreethtiruvaipati/Desktop/latex_to_mathml/clean_jsonl_mathml_final.jsonl'
    else:
        input_file = sys.argv[1]
        output_file = sys.argv[2]
        
    main(input_file, output_file)
