# Checks that angiogram prints the same with and without its cache, and measures both.
# Usage: python cache.py ANGIOGRAM REPO... [--time]
# Works on a copy of each REPO, a local clone, with a cache of its own. Runs nothing from REPO.
# --time measures instead: the median of five runs, in ms, and the size of the cache.
import os,shutil,statistics,subprocess,sys,tempfile,time
tool=os.path.abspath(sys.argv[1])
timing="--time" in sys.argv
repos=[a for a in sys.argv[2:] if a!="--time"]
def git(repo,*a): return subprocess.run(["git","-c","core.hooksPath=/dev/null","-c","user.name=x","-c","user.email=x@x","-C",repo,*a],check=True,capture_output=True).stdout.decode()
def run(env,repo,*a):
    r=subprocess.run([tool,repo,*a],env=env,stdin=subprocess.DEVNULL,capture_output=True)
    return r.returncode,r.stdout,r.stderr
def write(path,data):
    with open(path,"wb") as f: f.write(data)
def edit(path,data=b"\ndef added_here(): pass\nfunction addedHere() {}\n"):
    with open(path,"ab") as f: f.write(data)

def check(repo,env,cache):
    files=[os.path.join(repo,f) for f in git(repo,"ls-files","-z").split("\0") if f.endswith((".py",".go",".ts",".c"))]
    files=[f for f in files if os.path.isfile(f) and not os.path.islink(f) and 100<os.path.getsize(f)<900_000]
    asked=os.path.relpath(files[len(files)//2],repo)
    modes=[[],["--tags"],["--json"],["--json","--tags"],["--tests",asked]]
    count=0
    def same(step):
        nonlocal count
        for mode in modes:
            want=run(env,repo,*mode,"--no-cache")
            # Twice: the first finds the change, the second reads what the first kept.
            for _ in range(2):
                if run(env,repo,*mode)!=want: sys.exit(f"{repo}: {mode} differs after {step}")
                count+=1
    same("the first run")
    time.sleep(2.5) # until the files count as settled
    same("no change")
    if not os.listdir(cache): sys.exit("nothing was kept")
    edit(files[0]); same("an edit")
    # The first letter of a line changes and back again, within the same second.
    old=open(files[1],"rb").read()
    at=old.index(b"\n",len(old)//2)-1
    new=old[:at]+(b"q" if old[at:at+1]!=b"q" else b"z")+old[at+1:]
    for i in range(20):
        write(files[1],new if i%2==0 else old)
        if run(env,repo,"--json","--tags")!=run(env,repo,"--json","--tags","--no-cache"): sys.exit(f"{repo}: missed an edit of the same size")
    was=os.stat(files[1])
    write(files[1],new); os.utime(files[1],ns=(was.st_atime_ns,was.st_mtime_ns)); same("an edit of the same size with the old time")
    os.remove(files[2]); same("a deletion")
    os.rename(files[3],os.path.join(os.path.dirname(files[3]),"renamed_"+os.path.basename(files[3]))); same("a rename")
    git(repo,"checkout","-q","--force","HEAD"); git(repo,"clean","-fdq"); git(repo,"checkout","-q","-b","other")
    for f in files[4::7]: edit(f)
    for f in files[5::7]: os.remove(f)
    git(repo,"add","-A"); git(repo,"commit","-q","-m","other"); same("a new branch")
    git(repo,"checkout","-q","-"); same("a branch switch")
    git(repo,"checkout","-q","other"); same("a switch back")
    # Several at once, while a file changes.
    want=run(env,repo,"--tags","--no-cache")
    for i in range(10):
        os.utime(files[0])
        many=[subprocess.Popen([tool,repo,"--tags"],env=env,stdout=subprocess.PIPE) for _ in range(6)]
        for p in many:
            if (p.communicate()[0],p.returncode)!=(want[1],want[0]): sys.exit(f"{repo}: runs at once differ")
    same("runs at once")
    if [n for n in os.listdir(cache) if n.startswith(".")]: sys.exit("a temporary file is left")
    print(f"{os.path.basename(repo)}: {count} runs, all the same with and without the cache",flush=True)

def measure(repo,env,cache):
    time.sleep(2.5)
    files=[f for f in git(repo,"ls-files","-z").split("\0") if f.endswith((".py",".go",".ts",".c"))]
    one=os.path.join(repo,files[len(files)//2])
    def median(prepare,*a):
        took=[]
        for _ in range(5):
            prepare()
            start=time.perf_counter()
            subprocess.run([tool,repo,*a],env=env,stdout=subprocess.DEVNULL,check=True)
            took.append((time.perf_counter()-start)*1000)
        return statistics.median(took)
    nothing=lambda:None
    print(os.path.basename(repo),git(repo,"rev-parse","--short","HEAD").strip(),end=": ")
    print(f"no cache {median(nothing,'--no-cache'):.0f}, first {median(lambda:shutil.rmtree(cache,True)):.0f}",end=", ")
    print(f"second {median(nothing):.0f}, one file changed {median(lambda:edit(one)):.0f}, cache {sum(os.path.getsize(os.path.join(cache,n)) for n in os.listdir(cache))/1e6:.1f} MB",flush=True)

for source in repos:
    with tempfile.TemporaryDirectory() as folder:
        repo=os.path.join(folder,os.path.basename(os.path.abspath(source)))
        shutil.copytree(source,repo,symlinks=True)
        env={**os.environ,"XDG_CACHE_HOME":os.path.join(folder,"cache")}
        (measure if timing else check)(repo,env,os.path.join(folder,"cache","angiogram"))
