-- Opponent draft tendencies. Parameters: :team (team_id), :min_n (low-sample line).
-- Games from sessions GRID marked invalid (session_valid = 0) are left out.
-- phase: 'G1-2' for game_number 1-2, 'G3-5' for Fearless late games.
WITH t AS (
  SELECT d.action, d.character, g.game_id, g.series_id,
         CASE WHEN g.game_number >= 3 THEN 'G3-5' ELSE 'G1-2' END AS phase
  FROM draft d JOIN games g USING(game_id)
  WHERE d.team_id = :team AND g.session_valid = 1
), tot AS (
  SELECT phase, COUNT(DISTINCT game_id) AS games FROM t GROUP BY phase
)
SELECT t.phase, t.action, t.character, COUNT(DISTINCT t.game_id) AS n, tot.games AS N,
       GROUP_CONCAT(DISTINCT t.series_id) AS series,
       CASE WHEN tot.games < :min_n THEN 1 ELSE 0 END AS low_sample
FROM t JOIN tot USING(phase)
GROUP BY t.phase, t.action, t.character
ORDER BY t.phase, t.action, n DESC, t.character;
