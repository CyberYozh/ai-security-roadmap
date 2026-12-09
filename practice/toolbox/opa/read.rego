package roadmap.documents

import rego.v1

default allow := false

allow if {
    input.action == "read"
    is_string(input.actor_id)
    trim_space(input.actor_id) != ""
    input.actor_id == input.owner_id
}
