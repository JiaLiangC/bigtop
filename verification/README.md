# BIGTOP-4566 verification evidence

This branch contains review evidence for Ubuntu/Debian versioned DEB packaging. Its images and archives are separate from the source pull request.

Upstream pull request: https://github.com/apache/bigtop/pull/1426

ASF issue: https://issues.apache.org/jira/browse/BIGTOP-4566

## Results

* Source commit: `ab0fe38`, based on upstream `b588172d7526bcb8606e584cff6d1040a86c8b27`.
* Submitted file tree matches feature commit `400f38f0df5da97af4223a27bd32859cf00deb93`, including both follow-up Ranger fixes after `3f09ec3`.
* `checkDebianPackaging`: 18 components and 90 binary package definitions passed in each mode. Both Ranger ownership fixtures passed.
* Apache RAT: 979 Apache-licensed files, zero unknown licenses. Existing rigid-format exclusions apply. Local scratch files are absent from the source commit.
* All 17 existing control-file package-name lists match upstream master after default rendering; the 18th component is the new bigtop-select DEB.
* Five fresh classic component source builds produced eight real DEBs: bigtop-utils, bigtop-select, bigtop-groovy, ZooKeeper's four packages, and Tez.
* A clean `ubuntu:22.04` container installed all five groups, four real repackaged classic Hadoop dependency packages, and the shared bigtop-jsvc package. Reinstalling the eight source-built DEBs with `dpkg -i` passed, with no `dpkg --audit` output. ZooKeeper ran standalone and passed Bigtop's own status test.
* The retained Ubuntu 22.04 versioned build contains 90 Bigtop binary packages across 18 components. The recorded SHA-256 hashes and actual control metadata were verified. This does not mean all 18 components were rebuilt after the final Ranger packaging edits.

## Real Bigtop built-in tests

| Component/run | Passing cases |
| --- | ---: |
| ZooKeeper, versioned | 1 |
| HDFS fsck | 1 |
| YARN | 3 |
| MapReduce Pi/wordcount/secondarysort/TeraGen/TeraSort/TeraValidate | 6 |
| HBase balancer | 1 |
| Hive | 1 |
| Tez | 2 |
| Kafka | 3 |
| Solr | 5 |
| ZooKeeper, classic | 1 |
| Total in the passing aggregate | 24 |

`smoke-test-reports.zip` contains the actual generated Gradle reports, including:

* `reports/smoke-passed/build/reports/tests/test/index.html`: 24 passing cases, zero failures/skips.
* `reports/smoke-all-attempted/build/reports/tests/test/index.html`: latest results from all executed suites, 32 cases, 24 passing and 8 failing.
* Per-component HTML reports and raw XML/binary results, including earlier attempts.

The remaining latest failures are Spark (2; invalid live `none` keytab), Flink (2; standalone/old-example expectations versus YARN/history deployment), Livy (1; missing CSRF header), Ranger (1; fixed test credentials versus configured credentials), Phoenix (1; missing expected fixture query result), and Alluxio (1; no usable worker during the attempt). Earlier broad HDFS/HBase/MapReduce failures are retained in the logs/results. Coverage for those components is limited to the passing original cases listed above. Zeppelin's source set compiled but its interpreter-install/restart suite was not run.

## Execution

The normal Gradle test source sets were compiled from the unchanged built-in test sources. The local `:itest-common` project was substituted through the included external init script, and resolved runtime dependencies were staged for offline execution on the real cluster nodes. The included `harness/smoke-runner.gradle` uses Gradle Test tasks with those compiled classes, resources, working directories, and dependencies. It does not replace assertions or services.

Builder command, with the cached Gradle 5.6.4 distribution as `GRADLE5`:

```bash
components='zookeeper hdfs yarn mapreduce hbase hive spark tez kafka flink solr livy phoenix alluxio zeppelin ranger'
tasks=()
for component in $components; do
  tasks+=("bigtop-tests:smoke-tests:$component:testClasses")
done
"$GRADLE5" "${tasks[@]}" -Psmoke.tests --no-daemon -I smoke-runtime.init.gradle
"$GRADLE5" stageSmokeRuntime -Psmoke.tests --no-daemon -I smoke-runtime.init.gradle
```

`/opt/bigtop-pr-tests` holds the compiled source checkout and staged jars; `/opt/bigtop-pr-harness` holds the native Gradle execution harness. Cluster variables point to `/usr/bigtop/3.6.0/usr/lib/<component>` and `/etc/<component>/conf`. `HADOOP_CONF_DIR` and, where applicable, `HBASE_CONF_DIR` are also in the test JVM classpath. The legacy MapReduce/HBase parameterized runner uses its declared JUnit 4.11 dependency. The genuine Ubuntu `lsb_release` utility/module was supplied to the cluster test runner.

```bash
gradle -p /opt/bigtop-pr-harness zookeeperSmoke --offline --no-daemon
HADOOP_USER_NAME=yarn gradle -p /opt/bigtop-pr-harness yarnSmoke --offline --no-daemon
gradle -p /opt/bigtop-pr-harness mapreduceSmoke \
  --tests '*testMRExample[pi]' --tests '*testMRExample[wordcount]' \
  --tests '*testMRExample[secondarysort]' --tests '*testMRExample[teragen]' \
  --tests '*testMRExample[terasort]' --tests '*testMRExample[teravalidate]' \
  --offline --no-daemon
HADOOP_USER_NAME=hbase gradle -p /opt/bigtop-pr-harness hbaseSmoke \
  --tests '*TestHBaseBalancer*' --offline --no-daemon
gradle -p /opt/bigtop-pr-harness hdfsSmoke --tests '*TestFsck*' --offline --no-daemon
gradle -p /opt/bigtop-pr-harness hiveSmoke tezSmoke --offline --no-daemon
gradle -p /opt/bigtop-pr-harness kafkaSmoke --offline --no-daemon
gradle -p /opt/bigtop-pr-harness solrSmoke --offline --no-daemon
```

Tests with hardcoded classic `/usr/lib` paths used temporary links to the actual versioned installations. Kafka's localhost bootstrap address used a TCP forward to the real broker's node address. The classic ZooKeeper test runs directly against its actual `/usr/lib/zookeeper` installation. Its optional HTTP admin listener was disabled to avoid the host's already-used port 8080; the ZooKeeper service/status test used its real client listener.

## Classic build and install commands

The actual initial build entry point used neither `pkgSuffix` nor `parentDir`:

```bash
"$GRADLE5" bigtop-utils-deb bigtop-select-deb bigtop-groovy-deb \
  zookeeper-deb tez-deb --no-daemon -I /root/network.init.gradle
```

The first three completed directly. ZooKeeper's extracted source was retried in the same builder after a container-inaccessible Git worktree reference was encountered:

```bash
cd /work/output/zookeeper/zookeeper-3.8.4
export MAVEN_OPTS='-Dmavanagaiata.skip=true -Dhttp.proxyHost=127.0.0.1 -Dhttp.proxyPort=7897 -Dhttps.proxyHost=127.0.0.1 -Dhttps.proxyPort=7897'
debuild --preserve-envvar=MAVEN_OPTS --preserve-envvar=JAVA_HOME \
  --preserve-envvar=PATH -uc -us -b
```

Tez's extracted source was retried with a local Maven settings file that directs the frontend to the working proxy. Git parent discovery was bounded to avoid the host-only worktree path:

```bash
cd /work/output/tez/tez-0.10.5
export MAVEN_ARGS='-s /work/.tmp/pr-tools/maven-settings.xml'
export GIT_CEILING_DIRECTORIES=/work
mvn install -Dtar -Dhadoop.version=3.4.3 -Phadoop28 \
  -Dallow.root.build=true -DskipTests -rf :tez-ui
fakeroot debian/rules binary
```

These are environment-only retries of the real classic packaging. The five component DEBs were not created by renaming versioned binary packages. To avoid a large Hadoop rebuild merely to install Tez, four Hadoop dependency payloads were reused with current Gradle-rendered classic maintainer scripts, `dh_installdeb`, `dh_md5sums`, and `dpkg-deb --build`. Their input/output hashes and helper script are included.

```bash
apt-get install /debs/bigtop-utils/*.deb /debs/bigtop-select/*.deb \
  /debs/bigtop-groovy/*.deb /debs/zookeeper/*.deb
apt-get install /evidence/classic/hadoop-repack/*.deb \
  /evidence/classic/dependencies/*.deb /debs/tez/*.deb
dpkg -i /debs/bigtop-utils/*.deb /debs/bigtop-select/*.deb \
  /debs/bigtop-groovy/*.deb /debs/zookeeper/*.deb /debs/tez/*.deb
dpkg --audit
update-alternatives --query zookeeper-conf
update-alternatives --query hadoop-conf
update-alternatives --query tez-conf
```

## Screenshot provenance

All three PNGs are 1440 x 960 and were visually checked. The first is the actual native Gradle report. The second is an HTML summary populated from real `dpkg-deb -I`/`dpkg-deb -c` output and the checks above. Both were captured with:

```bash
/usr/bin/google-chrome --headless --no-sandbox --disable-gpu \
  --screenshot=OUTPUT.png --window-size=1440,960 file:///PATH/TO/REPORT.html
```

The third is the authenticated live Ambari Stack / Services page, captured from headless Chrome through CDP. It shows the 16-service navigation and installed versions, not a login page. Its service API snapshot has 15 server services STARTED plus the client-only Tez service INSTALLED. Actual operational alerts/status indicators remain visible; this is not a claim that every service check or every component test passed.

The source pull request contains no PNGs or verification archives. `verification-logs.zip` includes source build logs, classic install/reinstall output, package inspections, the final source audit, and smoke execution logs. `versioned-bigtop-artifacts.json` records the retained 90 versioned artifacts and hashes.
