#![no_std]

extern crate alloc;

pub mod evidence;
pub mod registry;

use core::cell::RefCell;
use sails_rs::prelude::*;

use evidence::{CommitmentInput, EvidenceCommitment, RegistryError};
use registry::RegistryState;

pub struct Blackbox<'a> {
    state: &'a RefCell<RegistryState>,
}

impl<'a> Blackbox<'a> {
    pub fn new(state: &'a RefCell<RegistryState>) -> Self {
        Self { state }
    }
}

#[sails_rs::service]
impl Blackbox<'_> {
    #[export]
    pub fn register_commitment(
        &mut self,
        input: CommitmentInput,
    ) -> Result<EvidenceCommitment, RegistryError> {
        self.state
            .borrow_mut()
            .register(Syscall::message_source(), Syscall::block_height(), input)
    }

    #[export]
    pub fn authorize_publisher(&mut self, publisher: ActorId) -> Result<(), RegistryError> {
        self.state
            .borrow_mut()
            .authorize_publisher(Syscall::message_source(), publisher)
    }

    #[export]
    pub fn revoke_publisher(&mut self, publisher: ActorId) -> Result<(), RegistryError> {
        self.state
            .borrow_mut()
            .revoke_publisher(Syscall::message_source(), publisher)
    }

    #[export]
    pub fn get_commitment(&self, commitment_id: u64) -> Option<EvidenceCommitment> {
        self.state.borrow().get_commitment(commitment_id)
    }

    #[export]
    pub fn get_by_execution(
        &self,
        publisher: ActorId,
        execution_id: [u8; 16],
    ) -> Option<EvidenceCommitment> {
        self.state
            .borrow()
            .get_by_execution(publisher, execution_id)
    }

    #[export]
    pub fn verify_commitment(
        &self,
        commitment_id: u64,
        input: CommitmentInput,
    ) -> Result<bool, RegistryError> {
        self.state.borrow().verify_commitment(commitment_id, input)
    }

    #[export]
    pub fn list_commitments(
        &self,
        after_id: u64,
        limit: u32,
    ) -> Result<Vec<EvidenceCommitment>, RegistryError> {
        self.state.borrow().list_commitments(after_id, limit)
    }

    #[export]
    pub fn is_authorized_publisher(&self, publisher: ActorId) -> bool {
        self.state.borrow().is_authorized_publisher(publisher)
    }

    #[export]
    pub fn total_commitments(&self) -> u64 {
        self.state.borrow().total_commitments()
    }

    #[export]
    pub fn total_publishers(&self) -> u32 {
        self.state.borrow().total_publishers()
    }

    #[export]
    pub fn owner(&self) -> ActorId {
        self.state.borrow().owner()
    }
}

pub struct Program {
    state: RefCell<RegistryState>,
}

#[sails_rs::program]
impl Program {
    pub fn create() -> Self {
        Self {
            state: RefCell::new(RegistryState::new(Syscall::message_source())),
        }
    }

    pub fn blackbox(&self) -> Blackbox<'_> {
        Blackbox::new(&self.state)
    }
}

#[cfg(test)]
mod service_tests {
    use super::*;
    use crate::evidence::PROTOCOL_VERSION;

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
    fn constructor_uses_runtime_owner() {
        let owner = ActorId::from(42);
        Syscall::with_message_source(owner);

        let program = Program::create();
        let service = program.blackbox();

        assert_eq!(service.owner(), owner);
        assert_eq!(service.total_commitments(), 0);
        assert_eq!(service.total_publishers(), 1);
    }

    #[test]
    fn registration_uses_runtime_identity() {
        let owner = ActorId::from(42);
        Syscall::with_message_source(owner);
        Syscall::with_block_height(100);

        let program = Program::create();
        let mut service = program.blackbox();

        let record = service.register_commitment(input()).unwrap();

        assert_eq!(record.publisher, owner);
        assert_eq!(record.block_height, 100);
        assert_eq!(record.commitment_id, 1);
    }

    #[test]
    fn unauthorized_runtime_caller_is_rejected() {
        Syscall::with_message_source(ActorId::from(42));

        let program = Program::create();
        let mut service = program.blackbox();

        Syscall::with_message_source(ActorId::from(99));

        assert_eq!(
            service.register_commitment(input()),
            Err(RegistryError::Unauthorized)
        );

        assert_eq!(service.total_commitments(), 0);
    }

    #[test]
    fn publisher_permission_lifecycle() {
        let owner = ActorId::from(42);
        let publisher = ActorId::from(77);

        Syscall::with_message_source(owner);

        let program = Program::create();
        let mut service = program.blackbox();

        service.authorize_publisher(publisher).unwrap();

        Syscall::with_message_source(publisher);
        Syscall::with_block_height(101);

        let record = service.register_commitment(input()).unwrap();

        assert_eq!(record.publisher, publisher);

        Syscall::with_message_source(owner);
        service.revoke_publisher(publisher).unwrap();

        Syscall::with_message_source(publisher);

        assert_eq!(
            service.register_commitment(input()),
            Err(RegistryError::Unauthorized)
        );

        assert_eq!(service.get_commitment(1), Some(record));
    }

    #[test]
    fn service_verifies_registered_evidence() {
        Syscall::with_message_source(ActorId::from(42));

        let program = Program::create();
        let mut service = program.blackbox();

        service.register_commitment(input()).unwrap();

        assert_eq!(service.verify_commitment(1, input()), Ok(true));

        let mut changed = input();
        changed.merkle_root = [9; 32];

        assert_eq!(service.verify_commitment(1, changed), Ok(false));
    }
}
