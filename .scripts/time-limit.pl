#!/usr/bin/perl
# time-limit.pl <seconds> <command...>: runs the command and exits with its status, or kills it and everything it
# started after <seconds> and exits 124 (macOS has no `timeout`). It kills by parent, not only by process group: `swift
# test` runs the tests in a new group, which a group kill leaves running. Ctrl-C is passed on the same way.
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
sub kill_tree { my $p = shift; kill 'STOP', $p; kill_tree($_) for split ' ', `pgrep -P $p`; kill 'KILL', $p }
sub stop { my $status = shift; kill_tree($pid); kill 'KILL', -$pid; waitpid $pid, 0; exit $status }
$SIG{ALRM} = sub { stop(124) };
$SIG{$_} = sub { stop(130) } for qw(INT TERM HUP);
alarm $limit;
waitpid $pid, 0;
exit($? & 127 ? 128 + ($? & 127) : $? >> 8);
