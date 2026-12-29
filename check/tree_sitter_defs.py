# Lists the definitions tree-sitter finds, as path:line:name, to compare with `blood-map --tags`.
# Usage: git -C repo ls-files | python tree_sitter_defs.py repo go   (needs tree-sitter-language-pack)
import sys,os
import tree_sitter_language_pack as T
from tree_sitter import Parser, Language
G={
'go':('go',{'function_declaration','method_declaration','type_spec','type_alias'},set()),
'rs':('rust',{'function_item','function_signature_item','struct_item','enum_item','trait_item','type_item','union_item','macro_definition','mod_item'},{'impl_item','foreign_mod_item'}),
'java':('java',{'class_declaration','interface_declaration','enum_declaration','record_declaration','annotation_type_declaration','method_declaration','constructor_declaration'},set()),
'c':('c',{'function_definition','struct_specifier','enum_specifier','union_specifier'},set()),
'cpp':('cpp',{'function_definition','struct_specifier','class_specifier','enum_specifier','union_specifier'},set()),
'cs':('csharp',{'class_declaration','interface_declaration','struct_declaration','enum_declaration','record_declaration','method_declaration','constructor_declaration','delegate_declaration'},set()),
'rb':('ruby',{'class','module','method','singleton_method'},set()),
'php':('php',{'class_declaration','interface_declaration','trait_declaration','enum_declaration','method_declaration','function_definition'},set()),
'kt':('kotlin',{'class_declaration','object_declaration','function_declaration','interface_declaration'},set()),
'swift':('swift',{'class_declaration','protocol_declaration','function_declaration','protocol_function_declaration','init_declaration','typealias_declaration','associatedtype_declaration'},set()),
'scala':('scala',{'class_definition','object_definition','trait_definition','function_definition','function_declaration','enum_definition','type_definition'},set()),
'lua':('lua',{'function_declaration'},set()),
'sh':('bash',{'function_definition'},set()),
}
EXT={'cc':'cpp','h':'c','hpp':'cpp','cxx':'cpp','zsh':'sh','bash':'sh'}
FUNC={'object_creation_expression','instance_expression','object_literal','anonymous_object_creation_expression','function_item','function_declaration','method_declaration','constructor_declaration','function_definition','method','singleton_method','protocol_function_declaration','closure_expression','lambda_expression','lambda_literal','func_literal','function_expression'}
BODY={'c','cpp'}
def name(n,s):
    x=n.child_by_field_name('name')
    if x is None and n.child_by_field_name('declarator') is not None:
        x=n.child_by_field_name('declarator')
        while x.child_by_field_name('declarator') is not None or x.type in('reference_declarator','parenthesized_declarator'):
            y=x.child_by_field_name('declarator') or (x.named_children[-1] if x.named_children else None)
            if y is None: break
            x=y
        while x.child_by_field_name('name') is not None: x=x.child_by_field_name('name')
    if x is None:
        for c in n.children:
            if c.type in('type_identifier','simple_identifier','identifier','word'): x=c;break
    return x
root,want=sys.argv[1],sys.argv[2]
P={}
for l in sys.stdin:
    rel=l.strip(); e=rel.rsplit('.',1)[-1]; e=EXT.get(e,e)
    if want=='cpp' and e=='c' and rel.endswith('.h'): e='cpp'
    if e!=want: continue
    if e not in P:
        lang=T.get_language(G[e][0]); P[e]=Parser(lang if isinstance(lang,Language) else Language(lang))
    try: src=open(os.path.join(root,rel),'rb').read()
    except OSError: continue
    if len(src)>1_000_000: continue
    st=[(P[e].parse(src).root_node,False)]
    while st:
        n,inf=st.pop()
        t=n.type
        if e=='cpp' and t in('field_declaration','declaration') and n.parent.type=='field_declaration_list' and not inf:
            d=n.child_by_field_name('declarator')
            while d is not None and d.type in('pointer_declarator','reference_declarator'): d=d.child_by_field_name('declarator') or (d.named_children[-1] if d.named_children else None)
            if d is not None and d.type=='function_declarator' and d.child_by_field_name('declarator').type!='parenthesized_declarator':
                x=name(n,src)
                if x is not None: print(f"{rel}:{x.start_point[0]+1}:{src[x.start_byte:x.end_byte].decode('utf8','replace').strip('~')}")
        if t in G[e][1] and n.is_named and not inf:
            ok = e not in BODY or n.child_by_field_name('body') is not None or any(c.type in('default_method_clause','delete_method_clause') for c in n.children)
            x=name(n,src)
            if t=='init_declaration': x=next((c for c in n.children if c.type=='init'),x)
            if ok and x is not None:
                nm=src[x.start_byte:x.end_byte].decode('utf8','replace')
                for sep in('::','.',':'): nm=nm.split(sep)[-1]
                print(f"{rel}:{x.start_point[0]+1}:{('operator' if nm.startswith('operator') else nm.strip('~?!=`').strip())}")
        if e=='lua' and not inf and t=='assignment_statement' and any(c.type=='expression_list' and c.named_children and c.named_children[0].type=='function_definition' for c in n.children):
            v=n.children[0]; nm=src[v.start_byte:v.end_byte].decode().split('.')[-1]; print(f"{rel}:{v.start_point[0]+1}:{nm}")
        inf2=inf or (t in FUNC)
        for c in n.children: st.append((c,inf2))
