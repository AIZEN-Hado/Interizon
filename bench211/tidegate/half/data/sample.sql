-- dump of the queue on host pier-2, 2 April 2025, payloads shortened
INSERT INTO jobs VALUES('1f0c','label-print','{"ref": "P-20931", "tray": 4}',5,'done',1743577200,1743577190);
INSERT INTO jobs VALUES('22ab','label-print','{"ref": "P-20932", "tray": 1}',5,'waiting',1743580860,1743577201);
INSERT INTO jobs VALUES('3d71','result-mail','{"ref": "P-20931", "to": "ward 7"}',0,'running',1743577260,1743577255);
INSERT INTO jobs VALUES('58e0','result-mail','{"ref": "P-20877", "to": "ward 2"}',0,'dead',1743577000,1743570000);
INSERT INTO jobs VALUES('6b13','archive','{"ref": "P-20877"}',-5,'waiting',1743584400,1743577300);
INSERT INTO attempts(job,started,ended,error) VALUES('1f0c',1743577201412,1743577203950,NULL);
INSERT INTO attempts(job,started,ended,error) VALUES('22ab',1743577204018,1743577234101,'printer offline');
INSERT INTO attempts(job,started,ended,error) VALUES('22ab',1743577270007,1743577300090,'printer offline');
INSERT INTO attempts(job,started,ended,error) VALUES('3d71',1743577261377,NULL,NULL);
INSERT INTO attempts(job,started,ended,error) VALUES('58e0',1743570001002,1743570031200,'mail relay refused');
