use alloc::collections::{BTreeMap, BTreeSet};
use sails_rs::prelude::*;

use crate::evidence::{
    CommitmentInput, EvidenceCommitment, MAX_COMMITMENTS, MAX_PUBLISHERS, RegistryError,
};

pub struct RegistryState {
    owner: ActorId,
    publishers: BTreeSet<ActorId>,
    commitments: BTreeMap<u64, EvidenceCommitment>,
    execution_index: BTreeMap<(ActorId, [u8; 16]), u64>,
}

impl RegistryState {
    pub fn new(owner: ActorId) -> Self {
        Self {
            owner,
            publishers: BTreeSet::new(),
            commitments: BTreeMap::new(),
            execution_index: BTreeMap::new(),
        }
    }

    pub fn owner(&self) -> ActorId {
        self.owner
    }

    pub fn is_authorized_publisher(&self, publisher: ActorId) -> bool {
        publisher == self.owner || self.publishers.contains(&publisher)
    }

    pub fn total_publishers(&self) -> u32 {
        self.publishers.len() as u32 + 1
    }

    pub fn authorize_publisher(
        &mut self,
        caller: ActorId,
        publisher: ActorId,
    ) -> Result<(), RegistryError> {
        if caller != self.owner {
            return Err(RegistryError::Unauthorized);
        }

        if publisher == ActorId::from([0u8; 32]) {
            return Err(RegistryError::InvalidPublisher);
        }

        if self.is_authorized_publisher(publisher) {
            return Err(RegistryError::PublisherAlreadyAuthorized);
        }

        if self.total_publishers() as usize >= MAX_PUBLISHERS {
            return Err(RegistryError::PublisherCapacityReached);
        }

        self.publishers.insert(publisher);

        Ok(())
    }

    pub fn revoke_publisher(
        &mut self,
        caller: ActorId,
        publisher: ActorId,
    ) -> Result<(), RegistryError> {
        if caller != self.owner {
            return Err(RegistryError::Unauthorized);
        }

        if publisher == self.owner {
            return Err(RegistryError::CannotRevokeOwner);
        }

        if !self.publishers.remove(&publisher) {
            return Err(RegistryError::PublisherNotAuthorized);
        }

        Ok(())
    }

    pub fn total_commitments(&self) -> u64 {
        self.commitments.len() as u64
    }

    pub fn register(
        &mut self,
        caller: ActorId,
        block_height: u32,
        input: CommitmentInput,
    ) -> Result<EvidenceCommitment, RegistryError> {
        if !self.is_authorized_publisher(caller) {
            return Err(RegistryError::Unauthorized);
        }

        input.validate()?;

        if self
            .execution_index
            .contains_key(&(caller, input.execution_id))
        {
            return Err(RegistryError::DuplicateCommitment);
        }

        if self.commitments.len() >= MAX_COMMITMENTS {
            return Err(RegistryError::RegistryCapacityReached);
        }

        let commitment_id = self.total_commitments() + 1;

        let commitment = EvidenceCommitment {
            commitment_id,
            execution_id: input.execution_id,
            merkle_root: input.merkle_root,
            chain_head: input.chain_head,
            event_count: input.event_count,
            protocol_version: input.protocol_version,
            publisher: caller,
            block_height,
        };

        self.execution_index
            .insert((caller, commitment.execution_id), commitment_id);

        self.commitments.insert(commitment_id, commitment.clone());

        Ok(commitment)
    }

    pub fn get_commitment(&self, commitment_id: u64) -> Option<EvidenceCommitment> {
        self.commitments.get(&commitment_id).cloned()
    }

    pub fn get_by_execution(
        &self,
        publisher: ActorId,
        execution_id: [u8; 16],
    ) -> Option<EvidenceCommitment> {
        let commitment_id = self.execution_index.get(&(publisher, execution_id))?;

        self.get_commitment(*commitment_id)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::evidence::PROTOCOL_VERSION;

    fn owner() -> ActorId {
        ActorId::from(42)
    }

    fn valid_input(id: u8) -> CommitmentInput {
        CommitmentInput {
            execution_id: [id; 16],
            merkle_root: [2; 32],
            chain_head: [3; 32],
            event_count: 5,
            protocol_version: PROTOCOL_VERSION,
        }
    }

    #[test]
    fn registry_starts_empty() {
        let registry = RegistryState::new(owner());

        assert_eq!(registry.owner(), owner());
        assert_eq!(registry.total_commitments(), 0);
    }

    #[test]
    fn owner_can_register_evidence() {
        let mut registry = RegistryState::new(owner());

        let record = registry.register(owner(), 100, valid_input(1)).unwrap();

        assert_eq!(record.commitment_id, 1);
        assert_eq!(record.execution_id, [1; 16]);
        assert_eq!(record.merkle_root, [2; 32]);
        assert_eq!(record.chain_head, [3; 32]);
        assert_eq!(record.event_count, 5);
        assert_eq!(record.publisher, owner());
        assert_eq!(record.block_height, 100);
        assert_eq!(registry.total_commitments(), 1);
    }

    #[test]
    fn commitment_ids_are_sequential() {
        let mut registry = RegistryState::new(owner());

        for id in 1u8..=5 {
            let record = registry.register(owner(), 100, valid_input(id)).unwrap();

            assert_eq!(record.commitment_id, id as u64);
        }

        assert_eq!(registry.total_commitments(), 5);
    }

    #[test]
    fn unauthorized_registration_is_rejected() {
        let mut registry = RegistryState::new(owner());

        let result = registry.register(ActorId::from(99), 100, valid_input(1));

        assert_eq!(result, Err(RegistryError::Unauthorized));

        assert_eq!(registry.total_commitments(), 0);
    }

    #[test]
    fn duplicate_execution_cannot_overwrite_evidence() {
        let mut registry = RegistryState::new(owner());

        let original = registry.register(owner(), 100, valid_input(1)).unwrap();

        let mut modified = valid_input(1);
        modified.merkle_root = [9; 32];

        assert_eq!(
            registry.register(owner(), 200, modified),
            Err(RegistryError::DuplicateCommitment)
        );

        assert_eq!(registry.get_commitment(1), Some(original));

        assert_eq!(registry.total_commitments(), 1);
    }

    #[test]
    fn invalid_input_does_not_change_state() {
        let mut registry = RegistryState::new(owner());

        let mut input = valid_input(1);
        input.event_count = 0;

        assert_eq!(
            registry.register(owner(), 100, input),
            Err(RegistryError::InvalidEventCount)
        );

        assert_eq!(registry.total_commitments(), 0);

        let record = registry.register(owner(), 100, valid_input(1)).unwrap();

        assert_eq!(record.commitment_id, 1);
    }

    #[test]
    fn evidence_can_be_retrieved_by_commitment_id() {
        let mut registry = RegistryState::new(owner());

        let record = registry.register(owner(), 100, valid_input(1)).unwrap();

        assert_eq!(registry.get_commitment(1), Some(record));

        assert_eq!(registry.get_commitment(999), None);
    }

    #[test]
    fn evidence_can_be_retrieved_by_execution_id() {
        let mut registry = RegistryState::new(owner());

        let record = registry.register(owner(), 100, valid_input(1)).unwrap();

        assert_eq!(registry.get_by_execution(owner(), [1; 16]), Some(record));

        assert_eq!(registry.get_by_execution(owner(), [99; 16]), None);
    }

    #[test]
    fn registry_capacity_is_enforced() {
        let mut registry = RegistryState::new(owner());

        for i in 1..=MAX_COMMITMENTS {
            let mut input = valid_input(1);
            input.execution_id = (i as u128).to_be_bytes();

            registry.register(owner(), 100, input).unwrap();
        }

        let mut extra = valid_input(1);
        extra.execution_id = ((MAX_COMMITMENTS + 1) as u128).to_be_bytes();

        assert_eq!(
            registry.register(owner(), 101, extra),
            Err(RegistryError::RegistryCapacityReached)
        );

        assert_eq!(registry.total_commitments(), MAX_COMMITMENTS as u64);

        assert!(registry.get_commitment(1).is_some());
    }
}

#[cfg(test)]
mod publisher_tests {
    use super::*;
    use crate::evidence::PROTOCOL_VERSION;

    fn owner() -> ActorId {
        ActorId::from(42)
    }

    fn publisher() -> ActorId {
        ActorId::from(77)
    }

    fn input() -> CommitmentInput {
        CommitmentInput {
            execution_id: [1; 16],
            merkle_root: [2; 32],
            chain_head: [3; 32],
            event_count: 5,
            protocol_version: PROTOCOL_VERSION,
        }
    }

    #[test]
    fn owner_is_authorized() {
        let r = RegistryState::new(owner());
        assert!(r.is_authorized_publisher(owner()));
        assert_eq!(r.total_publishers(), 1);
    }

    #[test]
    fn grant_permission() {
        let mut r = RegistryState::new(owner());
        assert_eq!(r.authorize_publisher(owner(), publisher()), Ok(()));
        assert!(r.is_authorized_publisher(publisher()));
        assert_eq!(r.total_publishers(), 2);
    }

    #[test]
    fn publisher_can_register() {
        let mut r = RegistryState::new(owner());
        r.authorize_publisher(owner(), publisher()).unwrap();
        let record = r.register(publisher(), 100, input()).unwrap();
        assert_eq!(record.publisher, publisher());
    }

    #[test]
    fn unauthorized_grant_is_rejected() {
        let mut r = RegistryState::new(owner());
        assert_eq!(
            r.authorize_publisher(ActorId::from(99), publisher()),
            Err(RegistryError::Unauthorized)
        );
    }

    #[test]
    fn privilege_escalation_is_rejected() {
        let mut r = RegistryState::new(owner());
        r.authorize_publisher(owner(), publisher()).unwrap();
        assert_eq!(
            r.authorize_publisher(publisher(), ActorId::from(99)),
            Err(RegistryError::Unauthorized)
        );
    }

    #[test]
    fn duplicate_publisher_is_rejected() {
        let mut r = RegistryState::new(owner());
        r.authorize_publisher(owner(), publisher()).unwrap();
        assert_eq!(
            r.authorize_publisher(owner(), publisher()),
            Err(RegistryError::PublisherAlreadyAuthorized)
        );
    }

    #[test]
    fn zero_publisher_is_rejected() {
        let mut r = RegistryState::new(owner());
        assert_eq!(
            r.authorize_publisher(owner(), ActorId::from([0u8; 32])),
            Err(RegistryError::InvalidPublisher)
        );
    }

    #[test]
    fn owner_cannot_be_revoked() {
        let mut r = RegistryState::new(owner());
        assert_eq!(
            r.revoke_publisher(owner(), owner()),
            Err(RegistryError::CannotRevokeOwner)
        );
    }

    #[test]
    fn revoked_publisher_cannot_register() {
        let mut r = RegistryState::new(owner());
        r.authorize_publisher(owner(), publisher()).unwrap();
        r.revoke_publisher(owner(), publisher()).unwrap();
        assert_eq!(
            r.register(publisher(), 100, input()),
            Err(RegistryError::Unauthorized)
        );
    }

    #[test]
    fn revocation_preserves_evidence() {
        let mut r = RegistryState::new(owner());
        r.authorize_publisher(owner(), publisher()).unwrap();
        let record = r.register(publisher(), 100, input()).unwrap();
        r.revoke_publisher(owner(), publisher()).unwrap();
        assert_eq!(r.get_commitment(1), Some(record));
    }

    #[test]
    fn unknown_publisher_cannot_be_revoked() {
        let mut r = RegistryState::new(owner());
        assert_eq!(
            r.revoke_publisher(owner(), publisher()),
            Err(RegistryError::PublisherNotAuthorized)
        );
    }

    #[test]
    fn publisher_cannot_revoke_others() {
        let mut r = RegistryState::new(owner());
        let other = ActorId::from(88);
        r.authorize_publisher(owner(), publisher()).unwrap();
        r.authorize_publisher(owner(), other).unwrap();
        assert_eq!(
            r.revoke_publisher(publisher(), other),
            Err(RegistryError::Unauthorized)
        );
        assert!(r.is_authorized_publisher(other));
    }

    #[test]
    fn publisher_capacity_is_enforced() {
        let mut r = RegistryState::new(owner());
        for id in 1000u64..1099u64 {
            r.authorize_publisher(owner(), ActorId::from(id)).unwrap();
        }
        assert_eq!(r.total_publishers(), 100);
        assert_eq!(
            r.authorize_publisher(owner(), ActorId::from(2000u64)),
            Err(RegistryError::PublisherCapacityReached)
        );
    }

    #[test]
    fn publishers_have_independent_namespaces() {
        let mut r = RegistryState::new(owner());
        let original = r.register(owner(), 100, input()).unwrap();
        r.authorize_publisher(owner(), publisher()).unwrap();
        let independent = r.register(publisher(), 200, input()).unwrap();

        assert_eq!(independent.commitment_id, 2);
        assert_eq!(independent.publisher, publisher());
        assert_eq!(r.get_commitment(1), Some(original));
        assert_eq!(
            r.register(publisher(), 300, input()),
            Err(RegistryError::DuplicateCommitment)
        );
    }
}

impl RegistryState {
    pub fn verify_commitment(
        &self,
        commitment_id: u64,
        input: CommitmentInput,
    ) -> Result<bool, RegistryError> {
        let record = self
            .commitments
            .get(&commitment_id)
            .ok_or(RegistryError::CommitmentNotFound)?;

        Ok(record.execution_id == input.execution_id
            && record.merkle_root == input.merkle_root
            && record.chain_head == input.chain_head
            && record.event_count == input.event_count
            && record.protocol_version == input.protocol_version)
    }

    pub fn list_commitments(
        &self,
        after_id: u64,
        limit: u32,
    ) -> Result<Vec<EvidenceCommitment>, RegistryError> {
        if limit == 0 || limit > crate::evidence::MAX_PAGE_SIZE {
            return Err(RegistryError::InvalidPageSize);
        }

        use core::ops::Bound::{Excluded, Unbounded};

        Ok(self
            .commitments
            .range((Excluded(after_id), Unbounded))
            .take(limit as usize)
            .map(|(_, record)| record.clone())
            .collect())
    }
}

#[cfg(test)]
mod verification_tests {
    use super::*;
    use crate::evidence::PROTOCOL_VERSION;

    fn setup() -> RegistryState {
        RegistryState::new(ActorId::from(42))
    }

    fn input(id: u8) -> CommitmentInput {
        CommitmentInput {
            execution_id: [id; 16],
            merkle_root: [2; 32],
            chain_head: [3; 32],
            event_count: 5,
            protocol_version: PROTOCOL_VERSION,
        }
    }

    #[test]
    fn matching_commitment_is_verified() {
        let mut r = setup();
        r.register(r.owner(), 100, input(1)).unwrap();
        assert_eq!(r.verify_commitment(1, input(1)), Ok(true));
    }

    #[test]
    fn modified_merkle_root_is_detected() {
        let mut r = setup();
        r.register(r.owner(), 100, input(1)).unwrap();
        let mut changed = input(1);
        changed.merkle_root = [9; 32];
        assert_eq!(r.verify_commitment(1, changed), Ok(false));
    }

    #[test]
    fn modified_chain_head_is_detected() {
        let mut r = setup();
        r.register(r.owner(), 100, input(1)).unwrap();
        let mut changed = input(1);
        changed.chain_head = [9; 32];
        assert_eq!(r.verify_commitment(1, changed), Ok(false));
    }

    #[test]
    fn modified_event_count_is_detected() {
        let mut r = setup();
        r.register(r.owner(), 100, input(1)).unwrap();
        let mut changed = input(1);
        changed.event_count = 4;
        assert_eq!(r.verify_commitment(1, changed), Ok(false));
    }

    #[test]
    fn wrong_execution_id_is_detected() {
        let mut r = setup();
        r.register(r.owner(), 100, input(1)).unwrap();
        assert_eq!(r.verify_commitment(1, input(2)), Ok(false));
    }

    #[test]
    fn wrong_protocol_version_is_detected() {
        let mut r = setup();
        r.register(r.owner(), 100, input(1)).unwrap();
        let mut changed = input(1);
        changed.protocol_version = 99;
        assert_eq!(r.verify_commitment(1, changed), Ok(false));
    }

    #[test]
    fn missing_commitment_is_reported() {
        let r = setup();
        assert_eq!(
            r.verify_commitment(999, input(1)),
            Err(RegistryError::CommitmentNotFound)
        );
    }

    #[test]
    fn empty_registry_returns_empty_page() {
        let r = setup();
        assert!(r.list_commitments(0, 10).unwrap().is_empty());
    }

    #[test]
    fn pagination_returns_ordered_records() {
        let mut r = setup();

        for id in 1u8..=5 {
            r.register(r.owner(), 100, input(id)).unwrap();
        }

        let first = r.list_commitments(0, 2).unwrap();
        let second = r.list_commitments(2, 2).unwrap();
        let third = r.list_commitments(4, 2).unwrap();

        assert_eq!(first.len(), 2);
        assert_eq!(first[0].commitment_id, 1);
        assert_eq!(first[1].commitment_id, 2);

        assert_eq!(second.len(), 2);
        assert_eq!(second[0].commitment_id, 3);
        assert_eq!(second[1].commitment_id, 4);

        assert_eq!(third.len(), 1);
        assert_eq!(third[0].commitment_id, 5);

        assert!(r.list_commitments(5, 2).unwrap().is_empty());
    }

    #[test]
    fn invalid_page_sizes_are_rejected() {
        let r = setup();

        assert_eq!(
            r.list_commitments(0, 0),
            Err(RegistryError::InvalidPageSize)
        );

        assert_eq!(
            r.list_commitments(0, 51),
            Err(RegistryError::InvalidPageSize)
        );
    }

    #[test]
    fn maximum_page_size_is_accepted() {
        let mut r = setup();

        for id in 1u8..=55 {
            r.register(r.owner(), 100, input(id)).unwrap();
        }

        assert_eq!(r.list_commitments(0, 50).unwrap().len(), 50);
        assert_eq!(r.list_commitments(50, 50).unwrap().len(), 5);
    }

    #[test]
    fn verification_does_not_modify_evidence() {
        let mut r = setup();
        let original = r.register(r.owner(), 100, input(1)).unwrap();

        let _ = r.verify_commitment(1, input(2));

        assert_eq!(r.get_commitment(1), Some(original));
        assert_eq!(r.total_commitments(), 1);
    }
}

#[cfg(test)]
mod namespace_tests {
    use super::*;
    use crate::evidence::PROTOCOL_VERSION;

    fn setup() -> (RegistryState, ActorId, ActorId) {
        let owner = ActorId::from(42);
        let publisher = ActorId::from(77);
        let mut r = RegistryState::new(owner);
        r.authorize_publisher(owner, publisher).unwrap();
        (r, owner, publisher)
    }

    fn input() -> CommitmentInput {
        CommitmentInput {
            execution_id: [1; 16],
            merkle_root: [2; 32],
            chain_head: [3; 32],
            event_count: 5,
            protocol_version: PROTOCOL_VERSION,
        }
    }

    #[test]
    fn same_execution_id_different_publishers() {
        let (mut r, a, b) = setup();
        let first = r.register(a, 100, input()).unwrap();
        let second = r.register(b, 101, input()).unwrap();

        assert_ne!(first.commitment_id, second.commitment_id);
        assert_eq!(r.total_commitments(), 2);
    }

    #[test]
    fn lookup_respects_publisher_namespace() {
        let (mut r, a, b) = setup();
        let first = r.register(a, 100, input()).unwrap();
        let second = r.register(b, 101, input()).unwrap();

        assert_eq!(r.get_by_execution(a, [1; 16]), Some(first));
        assert_eq!(r.get_by_execution(b, [1; 16]), Some(second));
    }

    #[test]
    fn unknown_namespace_returns_none() {
        let (mut r, a, b) = setup();
        r.register(a, 100, input()).unwrap();

        assert_eq!(r.get_by_execution(b, [1; 16]), None);
    }

    #[test]
    fn revoked_namespace_preserves_history() {
        let (mut r, a, b) = setup();
        let record = r.register(b, 100, input()).unwrap();

        r.revoke_publisher(a, b).unwrap();

        assert_eq!(r.get_by_execution(b, [1; 16]), Some(record));
        assert_eq!(
            r.register(b, 101, input()),
            Err(RegistryError::Unauthorized)
        );
    }

    #[test]
    fn reauthorization_does_not_reset_history() {
        let (mut r, a, b) = setup();
        let original = r.register(b, 100, input()).unwrap();

        r.revoke_publisher(a, b).unwrap();
        r.authorize_publisher(a, b).unwrap();

        assert_eq!(
            r.register(b, 200, input()),
            Err(RegistryError::DuplicateCommitment)
        );

        assert_eq!(r.get_by_execution(b, [1; 16]), Some(original));
    }
}
