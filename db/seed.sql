PRAGMA foreign_keys = ON;

INSERT INTO COACHES (Coach_Id, Coach_Name, Experience_Yrs) VALUES
    (1, 'Gautam Gambhir', 8),
    (2, 'Andrew McDonald', 11),
    (3, 'Brendon McCullum', 10),
    (4, 'Rob Walter', 14);

INSERT INTO TEAMS (Team_Id, Team_Name, Coach_Name, Founded_Year, Coach_Id) VALUES
    (1, 'India', 'Gautam Gambhir', 1932, 1),
    (2, 'Australia', 'Andrew McDonald', 1877, 2),
    (3, 'England', 'Brendon McCullum', 1877, 3),
    (4, 'South Africa', 'Rob Walter', 1889, 4);

INSERT INTO PLAYERS (Player_Id, Player_Name, Dob, Nationality, Role, Batting_Style, Bowling_Style, Team_Id) VALUES
    (101, 'Virat Kohli', '1988-11-05', 'Indian', 'Batsman', 'Right-hand bat', 'Right-arm medium', 1),
    (102, 'Jasprit Bumrah', '1993-12-06', 'Indian', 'Bowler', 'Right-hand bat', 'Right-arm fast', 1),
    (103, 'Rohit Sharma', '1987-04-30', 'Indian', 'Batsman', 'Right-hand bat', 'Right-arm offbreak', 1),
    (104, 'Ravindra Jadeja', '1988-12-06', 'Indian', 'All-Rounder', 'Left-hand bat', 'Slow left-arm orthodox', 1),
    (105, 'KL Rahul', '1992-04-18', 'Indian', 'Wicketkeeper', 'Right-hand bat', 'Right-arm medium', 1),
    (106, 'Pat Cummins', '1993-05-08', 'Australian', 'Bowler', 'Right-hand bat', 'Right-arm fast', 2),
    (107, 'Travis Head', '1993-12-29', 'Australian', 'Batsman', 'Left-hand bat', 'Right-arm offbreak', 2),
    (108, 'Steve Smith', '1989-06-02', 'Australian', 'Batsman', 'Right-hand bat', 'Right-arm legbreak', 2),
    (109, 'Joe Root', '1990-12-30', 'English', 'Batsman', 'Right-hand bat', 'Right-arm offbreak', 3),
    (110, 'Ben Stokes', '1991-06-04', 'English', 'All-Rounder', 'Left-hand bat', 'Right-arm fast-medium', 3),
    (111, 'Kagiso Rabada', '1995-05-25', 'South African', 'Bowler', 'Left-hand bat', 'Right-arm fast', 4);

INSERT INTO TOURNAMENT (Tournament_Id, Tournament_Name, Year, Sponsor) VALUES
    (1, 'ICC World Test Championship', 2025, 'Aramco'),
    (2, 'ICC Champions Trophy', 2025, 'DP World'),
    (3, 'Bilateral Cricket Season', 2025, 'IDFC First Bank');

INSERT INTO SERIES (Series_Id, Series_Name, Series_Type, Tournament_Id) VALUES
    (201, 'Border-Gavaskar Trophy', 'Test', 1),
    (202, 'India vs England ODI Series', 'ODI', 3),
    (203, 'Champions Trophy Group Stage', 'ODI', 2),
    (204, 'India vs South Africa T20I Series', 'T20I', 3);

INSERT INTO VENUES (Venue_Id, Stadium_Name, City, Country) VALUES
    (301, 'Wankhede Stadium', 'Mumbai', 'India'),
    (302, 'Narendra Modi Stadium', 'Ahmedabad', 'India'),
    (303, 'M. Chinnaswamy Stadium', 'Bengaluru', 'India'),
    (304, 'Melbourne Cricket Ground', 'Melbourne', 'Australia'),
    (305, 'Lords Cricket Ground', 'London', 'England');

INSERT INTO MATCHES (Match_Id, Match_Date, Match_Type, Result_Status, Venue_Id) VALUES
    (501, '2025-01-15', 'ODI', 'India won by 6 wickets', 301),
    (502, '2025-01-22', 'Test', 'India won by 112 runs', 302),
    (503, '2025-02-04', 'T20I', 'Australia won by 4 wickets', 304),
    (504, '2025-02-18', 'ODI', 'India won by 32 runs', 303),
    (505, '2025-03-01', 'T20I', 'Abandoned', 305);

INSERT INTO INNINGS (Innings_Id, Match_Id, Innings_No, Total_Score) VALUES
    (601, 501, 1, 284),
    (602, 501, 2, 287),
    (603, 502, 1, 412),
    (604, 502, 2, 300),
    (605, 503, 1, 192),
    (606, 503, 2, 196),
    (607, 504, 1, 318),
    (608, 504, 2, 286);

INSERT INTO BATTING_STATS (Batting_Stat_Id, Player_Id, Match_Id, Runs_Scored, Balls_Faced, Fours, Sixes, Strike_Rate, Dismissal_Type) VALUES
    (1, 101, 501, 112, 98, 10, 2, 114.29, 'Not Out'),
    (2, 103, 501, 74, 58, 8, 3, 127.59, 'Caught'),
    (3, 107, 501, 88, 79, 9, 2, 111.39, 'Bowled'),
    (4, 101, 502, 134, 210, 14, 1, 63.81, 'Caught'),
    (5, 104, 502, 82, 118, 9, 2, 69.49, 'LBW'),
    (6, 108, 502, 95, 175, 11, 0, 54.29, 'Bowled'),
    (7, 103, 503, 68, 41, 6, 5, 165.85, 'Caught'),
    (8, 107, 503, 91, 49, 10, 5, 185.71, 'Not Out'),
    (9, 101, 504, 96, 84, 9, 3, 114.29, 'Run Out'),
    (10, 105, 504, 62, 55, 6, 1, 112.73, 'Not Out'),
    (11, 109, 504, 84, 90, 8, 1, 93.33, 'Caught');

INSERT INTO BOWLING_STATS (Bowling_Stat_Id, Player_Id, Match_Id, Innings_Id, Overs_Bowled, Maidens_Over, Runs_Conceded, Wickets_Taken) VALUES
    (1, 102, 501, 601, 10.0, 1, 44, 4),
    (2, 104, 501, 601, 10.0, 0, 51, 2),
    (3, 106, 501, 602, 9.4, 0, 56, 3),
    (4, 102, 502, 604, 24.0, 5, 68, 5),
    (5, 104, 502, 604, 28.0, 6, 74, 6),
    (6, 106, 502, 603, 25.0, 4, 85, 5),
    (7, 102, 503, 606, 4.0, 0, 29, 2),
    (8, 106, 503, 605, 4.0, 0, 34, 3),
    (9, 102, 504, 608, 10.0, 1, 42, 3),
    (10, 104, 504, 608, 10.0, 1, 46, 3),
    (11, 111, 504, 607, 10.0, 0, 58, 2);

INSERT INTO FIELDING_STATS (Fielding_Stat_Id, Player_Id, Match_Id, Innings_Id, Catches, Stumpings, Run_Outs) VALUES
    (1, 105, 501, 601, 2, 1, 0),
    (2, 104, 501, 601, 2, 0, 1),
    (3, 101, 502, 604, 3, 0, 0),
    (4, 108, 502, 603, 2, 0, 0),
    (5, 105, 504, 608, 2, 1, 1),
    (6, 110, 504, 607, 1, 0, 1);

INSERT INTO TEAM_MATCHES (Team_Id, Match_Id) VALUES
    (1, 501),
    (2, 501),
    (1, 502),
    (2, 502),
    (1, 503),
    (2, 503),
    (1, 504),
    (3, 504),
    (1, 505),
    (3, 505);

INSERT INTO PLAYER_SERIES (Player_Id, Series_Id) VALUES
    (101, 201),
    (102, 201),
    (104, 201),
    (106, 201),
    (107, 201),
    (108, 201),
    (101, 202),
    (103, 202),
    (105, 202),
    (109, 202),
    (110, 202),
    (102, 203),
    (111, 203);

INSERT INTO PLAYER_MATCHES (Player_Id, Match_Id) VALUES
    (101, 501),
    (102, 501),
    (103, 501),
    (104, 501),
    (105, 501),
    (106, 501),
    (107, 501),
    (101, 502),
    (102, 502),
    (104, 502),
    (106, 502),
    (108, 502),
    (102, 503),
    (103, 503),
    (106, 503),
    (107, 503),
    (101, 504),
    (102, 504),
    (104, 504),
    (105, 504),
    (109, 504),
    (110, 504),
    (111, 504);
