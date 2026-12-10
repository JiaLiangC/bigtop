#!/bin/bash
set -euo pipefail
exec > /evidence/logs/classic-install-verification.log 2>&1
cat /etc/os-release
printf '\nInstalled real DEB packages\n'
dpkg-query -W -f='${Package}\t${Version}\t${Status}\n' bigtop-utils bigtop-select bigtop-groovy bigtop-jsvc zookeeper zookeeper-server zookeeper-native zookeeper-rest hadoop hadoop-hdfs hadoop-yarn hadoop-mapreduce tez
printf '\nAudit must be empty\n'
test -z "$(dpkg --audit)"
printf '\nClassic configuration alternatives\n'
for component in zookeeper hadoop tez; do
  update-alternatives --query "$component-conf"
  test -d "/etc/$component/conf"
done
test -d /usr/lib/zookeeper
test -d /usr/lib/tez
test -d /etc/zookeeper/conf.dist
test -d /etc/tez/conf.dist
test ! -e /usr/bigtop/3.6.0/usr/lib/zookeeper
printf '\nReinstall source-built classic packages with dpkg -i\n'
dpkg -i /debs/bigtop-utils/*.deb /debs/bigtop-select/*.deb /debs/bigtop-groovy/*.deb /debs/zookeeper/*.deb /debs/tez/*.deb
test -z "$(dpkg --audit)"
export JAVA_HOME=/usr/lib/jvm/java-8-openjdk-amd64
/usr/lib/zookeeper/bin/zkServer.sh status
printf '\nCLASSIC_INSTALL_ALTERNATIVES_REINSTALL_AND_SERVICE=PASS\n'
