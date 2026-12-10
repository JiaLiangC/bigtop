"""Reuse compiled Hadoop payloads to satisfy the real classic Tez dependencies.

The five requested component builds are separate source builds. This helper
avoids recompiling Hadoop solely to install Tez. It uses current Gradle-rendered
classic maintainer scripts and records the input and output artifact hashes.
"""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess

repo = Path('/existing/pool')
root = Path('/evidence/classic/hadoop-repack')
root.mkdir(parents=True, exist_ok=True)
subprocess.run(['tar','xf','/work/build/hadoop/deb/hadoop_3.4.3-1.debian.tar.xz','-C',str(root)],check=True)
prefix = '/usr/bigtop/3.6.0'
receipts = []
for name in ['hadoop','hadoop-hdfs','hadoop-yarn','hadoop-mapreduce']:
    package = repo / (name.replace('hadoop','hadoop-3-6-0',1)+'_3.4.3-1_amd64.deb')
    stage = root/'debian'/name
    subprocess.run(['dpkg-deb','--extract',str(package),str(stage)],check=True)
    nested = stage/prefix.lstrip('/')
    shutil.copytree(nested,stage,dirs_exist_ok=True,symlinks=True)
    shutil.rmtree(stage/'usr/bigtop')
    for directory, dirs, files in os.walk(stage):
        for child in dirs+files:
            path = Path(directory)/child
            if path.is_symlink():
                target = os.readlink(path)
                if prefix in target:
                    path.unlink()
                    path.symlink_to(target.replace(prefix,''))
            elif path.is_file():
                data = path.read_bytes()
                if b'\0' not in data and prefix.encode() in data:
                    path.write_bytes(data.replace(prefix.encode(),b''))
    subprocess.run(['dh_installdeb','-p'+name],cwd=root,check=True)
    control = subprocess.check_output(['dpkg-deb','--field',str(package)],text=True)
    control = control.replace('-3-6-0','').replace(prefix,'')
    (stage/'DEBIAN/control').write_text(control)
    subprocess.run(['dh_md5sums','-p'+name],cwd=root,check=True)
    output = root/(name+'_3.4.3-1_amd64.deb')
    subprocess.run(['dpkg-deb','--build','--root-owner-group',str(stage),str(output)],check=True)
    receipts.append({'package':name,'method':'reuse compiled versioned payload; current rendered classic maintainer scripts; dh_installdeb; dh_md5sums; dpkg-deb --build','input':str(package),'input_sha256':hashlib.sha256(package.read_bytes()).hexdigest(),'output':str(output),'output_sha256':hashlib.sha256(output.read_bytes()).hexdigest()})
(root/'receipt.json').write_text(json.dumps(receipts,indent=2)+'\n')
