package roadmap.documents_test

import rego.v1
import data.roadmap.documents.allow

test_read_own_document if {
    allow with input as {"action": "read", "actor_id": "anna", "owner_id": "anna"}
}

test_deny_foreign_owner if {
    not allow with input as {"action": "read", "actor_id": "anna", "owner_id": "ivan"}
}

test_deny_missing_owner if {
    not allow with input as {"action": "read", "actor_id": "anna"}
}

test_deny_empty_identity if {
    not allow with input as {"action": "read", "actor_id": "", "owner_id": ""}
}

test_deny_write if {
    not allow with input as {"action": "write", "actor_id": "anna", "owner_id": "anna"}
}
