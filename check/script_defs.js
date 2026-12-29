// Lists the definitions the TypeScript compiler finds, as path:line:name, to compare with `blood-map --tags`.
// Usage: git -C repo ls-files '*.ts' '*.tsx' '*.js' | node script_defs.js repo   (needs the typescript 5 package)
const ts=require('typescript'),fs=require('fs'),path=require('path');const root=process.argv[2];
const fn=x=>x&&(ts.isArrowFunction(x)||ts.isFunctionExpression(x));
for(const rel of fs.readFileSync(0,'utf8').trim().split('\n')){
 const s=ts.createSourceFile(rel,fs.readFileSync(path.join(root,rel),'utf8'),ts.ScriptTarget.Latest,true);
 const put=n=>{if(n&&(ts.isIdentifier(n)||ts.isPrivateIdentifier(n)))console.log(`${rel}:${s.getLineAndCharacterOfPosition(n.getStart()).line+1}:${n.text.replace(/^#/,'')}`)};
 const mod=st=>{for(const n of st){
  if(ts.isFunctionDeclaration(n)||ts.isInterfaceDeclaration(n)||ts.isTypeAliasDeclaration(n)||ts.isEnumDeclaration(n))put(n.name);
  else if(ts.isClassDeclaration(n)){put(n.name);for(const m of n.members){
    if(ts.isConstructorDeclaration(m)){const t=m.getChildren().find(c=>c.kind===ts.SyntaxKind.ConstructorKeyword);console.log(`${rel}:${s.getLineAndCharacterOfPosition(t.getStart()).line+1}:constructor`)}
    else if(ts.isMethodDeclaration(m)||ts.isAccessor(m)||(ts.isPropertyDeclaration(m)&&m.initializer&&ts.isArrowFunction(m.initializer)))put(m.name)}}
  else if(ts.isModuleDeclaration(n)){put(n.name);let b=n.body;while(b&&ts.isModuleDeclaration(b))b=b.body;if(b&&b.statements)mod(b.statements)}
  else if(ts.isVariableStatement(n)){const ex=n.modifiers?.some(m=>m.kind===ts.SyntaxKind.ExportKeyword);for(const d of n.declarationList.declarations)if(ex||fn(d.initializer))put(d.name)}
 }};mod(s.statements)}
