use sails_rs::prelude::*;

pub const PROTOCOL_VERSION: u16 = 1;

pub const MAX_COMMITMENTS: usize = 10_000;
pub const MAX_PUBLISHERS: usize = 100;
pub const MAX_PAGE_SIZE: u32 = 50;

#[sails_rs::sails_type]
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct CommitmentInput {
    pub execution_id: [u8; 16],
    pub merkle_root: [u8; 32],
    pub chain_head: [u8; 32],
    pub event_count: u64,
    pub protocol_version: u16,
}

#[sails_rs::sails_type]
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct EvidenceCommitment {
    pub commitment_id: u64,
    pub execution_id: [u8; 16],
    pub merkle_root: [u8; 32],
    pub chain_head: [u8; 32],
    pub event_count: u64,
    pub protocol_version: u16,
    pub publisher: ActorId,
    pub block_height: u32,
}

#[sails_rs::sails_type]
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum RegistryError {
    Unauthorized,
    InvalidExecutionId,
    InvalidMerkleRoot,
    InvalidChainHead,
    InvalidEventCount,
    UnsupportedProtocolVersion,
    DuplicateCommitment,
    CommitmentNotFound,
    RegistryCapacityReached,
    PublisherCapacityReached,
    PublisherAlreadyAuthorized,
    PublisherNotAuthorized,
    CannotRevokeOwner,
    InvalidPublisher,
    InvalidPageSize,
}

impl CommitmentInput {
    pub fn validate(&self) -> Result<(), RegistryError> {
        if self.execution_id == [0; 16] {
            return Err(RegistryError::InvalidExecutionId);
        }

        if self.merkle_root == [0; 32] {
            return Err(RegistryError::InvalidMerkleRoot);
        }

        if self.chain_head == [0; 32] {
            return Err(RegistryError::InvalidChainHead);
        }

        if self.event_count == 0 {
            return Err(RegistryError::InvalidEventCount);
        }

        if self.protocol_version != PROTOCOL_VERSION {
            return Err(RegistryError::UnsupportedProtocolVersion);
        }

        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn valid_input() -> CommitmentInput {
        CommitmentInput {
            execution_id: [1; 16],
            merkle_root: [2; 32],
            chain_head: [3; 32],
            event_count: 3,
            protocol_version: PROTOCOL_VERSION,
        }
    }

    #[test]
    fn valid_commitment_is_accepted() {
        assert_eq!(valid_input().validate(), Ok(()));
    }

    #[test]
    fn empty_execution_id_is_rejected() {
        let mut input = valid_input();
        input.execution_id = [0; 16];

        assert_eq!(input.validate(), Err(RegistryError::InvalidExecutionId));
    }

    #[test]
    fn empty_merkle_root_is_rejected() {
        let mut input = valid_input();
        input.merkle_root = [0; 32];

        assert_eq!(input.validate(), Err(RegistryError::InvalidMerkleRoot));
    }

    #[test]
    fn genesis_chain_head_is_rejected() {
        let mut input = valid_input();
        input.chain_head = [0; 32];

        assert_eq!(input.validate(), Err(RegistryError::InvalidChainHead));
    }

    #[test]
    fn zero_event_count_is_rejected() {
        let mut input = valid_input();
        input.event_count = 0;

        assert_eq!(input.validate(), Err(RegistryError::InvalidEventCount));
    }

    #[test]
    fn unsupported_protocol_is_rejected() {
        let mut input = valid_input();
        input.protocol_version = 99;

        assert_eq!(
            input.validate(),
            Err(RegistryError::UnsupportedProtocolVersion)
        );
    }
}
