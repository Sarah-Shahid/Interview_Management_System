# Schema Mapping and Normalization: users, candidates

## 1. ER to relational mapping
- User entity -> users(**id**, name, email, password_hash, role, active)
- Candidate entity -> candidates(**id**, name, yoe, notes, resume_text)
- User 1:N Interview -> foreign key interviews.interviewer_id references users.id
- Candidate 1:N Interview -> foreign key interviews.candidate_id references candidates.id

## 2. Constraints
| Table | Constraint | Rule |
|---|---|---|
| users | PRIMARY KEY (id) | Identifies each user |
| users | uq_users_email | Email is unique |
| users | ck_users_role | Role is Interviewer or Admin |
| users | NOT NULL | name, email, password_hash, role, active |
| candidates | PRIMARY KEY (id) | Identifies each candidate |
| candidates | ck_candidates_yoe | yoe >= 0 |
| candidates | NOT NULL | name, yoe |

## 3. Functional dependencies

### users
- id -> name, email, password_hash, role, active
- email -> id, name, password_hash, role, active
- Candidate keys: {id}, {email}

### candidates
- id -> name, yoe, notes, resume_text
- Candidate key: {id}
- name is not a determinant, because two candidates can share a name.

## 4. Normal form proof

### 1NF
Every column holds one value per row and there are no repeating groups.
notes and resume_text are free text that is read and written as a whole.

### 2NF
Each candidate key is a single column, so partial dependencies cannot exist.

### 3NF
No non-key column determines another non-key column.
The Junior/Mid/Senior band depends on yoe, so it is computed and not stored.

### BCNF
The left side of every non-trivial dependency (id or email in users,
id in candidates) is a candidate key. Both tables are in BCNF.