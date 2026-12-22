#!/usr/bin/perl
# time-limit.pl <seconds> <command...>: runs the command and exits with its status, or kills it and everything it
# started after <seconds> and exits 124 (macOS has no `timeout`). Killing its process group isn't enough: `swift test`
# runs the tests in a new group, and some tests start a child in its own session. So it walks the process tree and
# kills every group it finds there too. Ctrl-C is passed on the same way.
use strict;
use warnings;

my $limit = shift;
my $pid = fork // die "fork: $!";
if (!$pid) {
    setpgrp(0, 0);
    open STDIN, '<', '/dev/null';
    exec @ARGV or die "$ARGV[0]: $!\n";
}
setpgrp($pid, $pid);    # also here, so the group exists before any signal is sent to it
# Each process is stopped before its children are listed, so none is started or orphaned meanwhile.
my (@tree, %groups);
sub freeze {
    my $p = shift;
    kill 'STOP', $p;
    push @tree, $p;
    my $group = getpgrp $p;
    $groups{$group} = 1 if $group && $group > 1 && $group != getpgrp 0;
    freeze($_) for split ' ', `pgrep -P $p`;
}
sub stop { my $status = shift; freeze($pid); kill 'KILL', @tree, map { -$_ } keys %groups; waitpid $pid, 0; exit $status }
$SIG{ALRM} = sub { stop(124) };
$SIG{$_} = sub { stop(130) } for qw(INT TERM HUP);
alarm $limit;
waitpid $pid, 0;
exit($? & 127 ? 128 + ($? & 127) : $? >> 8);
