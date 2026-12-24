use strict;
use warnings;
use DBI;
use JSON::PP;
use EFI::GNT::GND::Schema;
use EFI::GNT::GND::Reader;

my $rows = decode_json(do {local $/; <STDIN>})->{records};
my $db = DBI->connect("dbi:SQLite:dbname=records.sqlite", "", "", {RaiseError=>1, AutoCommit=>0});
EFI::GNT::GND::Schema->new(dbh=>$db)->initializeDatabase();
my $query = $db->prepare("INSERT INTO attributes(sort_key, accession, cluster_num) VALUES(?,?,1)");
my $edge = $db->prepare("INSERT INTO neighbors(query_key, accession) VALUES(?,?)");
my $id = 0;
for my $r (@$rows) {
    $query->execute(++$id, $r->{item_id});
    $edge->execute($id, $_) for @{$r->{neighbors}};
}
$db->commit;
$db->disconnect;
my $reader = EFI::GNT::GND::Reader->new();
$reader->load("records.sqlite");
my @result;
for my $r (@$rows) {
    my @neighbors = $reader->getNeighborIds($r->{item_id});
    push @result, {item_id=>$r->{item_id}, neighbor_count=>scalar @neighbors};
}
print encode_json({records=>\@result});
