# Measures `angiogram --tests` on real commits that changed code and tests together: how many of the
# tests a commit changed are listed when only its other files are given?
# Usage: python affected_tests.py ANGIOGRAM REPO COMMIT [N]
# REPO is a full local clone. Takes the newest N (20) such commits up to COMMIT. Runs nothing from REPO.
import os,re,statistics,subprocess,sys,tarfile,tempfile,io
tool,repo,start=os.path.abspath(sys.argv[1]),sys.argv[2],sys.argv[3]
count=int(sys.argv[4]) if len(sys.argv)>4 else 20
# This rule is the script's own, on purpose: it must not repeat the program's table.
SOURCE=re.compile(r"\.(py|go|[cm]?[jt]sx?)$")
TEST=re.compile(r"(^|/)test_[^/]*\.py$|_test\.(py|go)$|\.test\.[cm]?[jt]sx?$")
def git(*a): return subprocess.run(["git","-C",repo,*a],check=True,capture_output=True).stdout
def names(raw): return [x.decode("utf-8","replace") for x in raw.split(b"\0") if x]
seen=whole=unsure=silent=changed=found=0
shares=[]
print("commit      changed tests  listed  of all tests  exit")
for commit in git("rev-list","--no-merges","--min-parents=1",start).decode().split():
    if seen==count: break
    files=names(git("diff","--no-renames","--name-only","-z",commit+"^",commit))
    there=set(names(git("ls-tree","-r","--name-only","-z",commit)))
    tests={f for f in files if TEST.search(f) and f in there}
    # Changed tests are held back: given, they would only list themselves.
    given=[f for f in files if not TEST.search(f)]
    if not tests or not any(SOURCE.search(f) for f in given): continue
    with tempfile.TemporaryDirectory() as folder:
        with tarfile.open(fileobj=io.BytesIO(git("archive",commit))) as tar:
            tar.extractall(folder,[m for m in tar if m.isfile()]) # no links, so nothing lands outside
        run=subprocess.run([tool,folder,"--tests","--no-cache"],input="\n".join(given)+"\n",capture_output=True,text=True)
    if run.returncode not in (0,3): sys.exit(f"{commit}: {run.stderr}")
    listed={line.split("\t",1)[1] for line in run.stdout.splitlines()}
    every={f for f in there if TEST.search(f)}
    hit=tests&listed
    share=len(every&listed)/len(every)
    miss=hit!=tests
    seen+=1; changed+=len(tests); found+=len(hit); whole+=not miss; shares.append(share)
    unsure+=run.returncode==3; silent+=miss and run.returncode==0
    print(f"{commit[:10]}  {len(tests):13}  {len(hit):6}  {share:12.0%}  {run.returncode:4}")
    for f in sorted(tests-listed): print("    missed",f)
if not seen: sys.exit("no such commits")
print(f"{seen} commits: {found} of {changed} changed tests listed ({found/changed:.0%}); all of them in {whole} commits")
print(f"median share of all tests listed: {statistics.median(shares):.0%}")
print(f"exit 3, run all tests: {unsure} commits; missed a test with exit 0: {silent} commits")
