CREATE INDEX game_title_idx IF NOT EXISTS
FOR (g:Game)
ON (g.title);
