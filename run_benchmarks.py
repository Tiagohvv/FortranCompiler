import os
import sys

# Adicionar src ao path para importar os módulos do compilador
sys.path.append(os.path.join(os.getcwd(), 'src'))

from yaccer import parser, lexer, Context, _split_program_vm, load_utilities
from optimizations import fold_constants, optimize_vm_code

def run_benchmarks():
    tests_dir = 'tests'
    output_dir = 'benchmarks'
    
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        
    test_files = [f for f in os.listdir(tests_dir) if f.endswith('.f90')]
    
    for test_file in test_files:
        print(f"Processando {test_file}...")
        test_path = os.path.join(tests_dir, test_file)
        test_name = os.path.splitext(test_file)[0]
        
        with open(test_path, 'r', encoding='utf-8') as f:
            source = f.read()
            
        lexer.lineno = 1
        ast = parser.parse(source, lexer=lexer)
        if not ast:
            print(f"  Erro ao processar {test_file}")
            continue
            
        context_pre = Context()
        body_code, subprogram_code = _split_program_vm(ast, context_pre)
        allocations = ["PUSHI 0"] * context_pre.next_offset
        utils_path = os.path.join('src', '..', 'utils')
        support_functions = load_utilities(utils_path, context_pre)
        pre_opt_code = "\n".join(allocations + ["START"] + body_code.splitlines() + ["STOP"] + subprogram_code.splitlines() + support_functions)
        
        with open(os.path.join(output_dir, f"{test_name}_pre_opt.vm"), 'w') as f:
            f.write(pre_opt_code)
            
        ast = fold_constants(ast)
        with open(os.path.join(output_dir, f"{test_name}_ast.txt"), 'w') as f:
            f.write(ast.to_string())
            
        context_pos = Context()
        body_code, subprogram_code = _split_program_vm(ast, context_pos)
        allocations = ["PUSHI 0"] * context_pos.next_offset
        support_functions = load_utilities(utils_path, context_pos)
        pos_opt_code = "\n".join(allocations + ["START"] + body_code.splitlines() + ["STOP"] + subprogram_code.splitlines() + support_functions)
        pos_opt_code = optimize_vm_code(pos_opt_code)
        
        with open(os.path.join(output_dir, f"{test_name}_pos_opt.vm"), 'w') as f:
            f.write(pos_opt_code)

    print(f"\nConcluído! Resultados guardados na pasta '{output_dir}'.")

if __name__ == "__main__":
    run_benchmarks()
