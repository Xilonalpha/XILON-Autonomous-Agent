# Social publication coordination

Manual publication cannot bypass scheduled, executing or unreconciled reservations. Scheduled publication passes its exact reservation ID. Scheduling rejects existing publication attempts. Both checks use immediate SQLite transactions. This covers text adapters (X, Facebook, LinkedIn, Reddit); media adapters retain their separate state machines. No external posts are made by tests.
