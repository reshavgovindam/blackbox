use ::blackbox_client::{BlackboxClient as _, BlackboxClientCtors as _, blackbox::*};

#[allow(unused_imports)]
use sails_rs::{client::*, gtest::*, prelude::*};

fn evidence_input() -> CommitmentInput {
    CommitmentInput {
        execution_id: [1; 16],
        merkle_root: [2; 32],
        chain_head: [3; 32],
        event_count: 5,
        protocol_version: 1,
    }
}

#[tokio::test]
async fn evidence_lifecycle_works() {
    let env = GtestEnv::system_default();

    let code_id = env.system().submit_code(::blackbox::WASM_BINARY);

    let program = env
        .deploy::<::blackbox_client::BlackboxClientProgram>(code_id, b"blackbox-evidence".to_vec())
        .create()
        .await
        .unwrap();

    let mut service = program.blackbox();

    let owner = ActorId::from(DEFAULT_USER_ALICE);

    assert_eq!(service.owner().await.unwrap(), owner);

    assert_eq!(service.total_commitments().await.unwrap(), 0);

    assert_eq!(service.total_publishers().await.unwrap(), 1);

    assert!(service.is_authorized_publisher(owner).await.unwrap());

    let input = evidence_input();

    let record = service
        .register_commitment(input.clone())
        .await
        .unwrap()
        .unwrap();

    assert_eq!(record.commitment_id, 1);
    assert_eq!(record.publisher, owner);
    assert_eq!(record.event_count, 5);
    assert_eq!(record.merkle_root, [2; 32]);
    assert_eq!(record.chain_head, [3; 32]);

    assert_eq!(
        service.get_commitment(1).await.unwrap(),
        Some(record.clone())
    );

    assert_eq!(
        service.get_by_execution(owner, [1; 16]).await.unwrap(),
        Some(record.clone())
    );

    assert_eq!(
        service.verify_commitment(1, input.clone()).await.unwrap(),
        Ok(true)
    );

    let mut modified = input.clone();
    modified.merkle_root = [9; 32];

    assert_eq!(
        service.verify_commitment(1, modified).await.unwrap(),
        Ok(false)
    );

    assert_eq!(
        service.register_commitment(input).await.unwrap(),
        Err(RegistryError::DuplicateCommitment)
    );

    assert_eq!(
        service.list_commitments(0, 10).await.unwrap().unwrap(),
        vec![record]
    );

    assert_eq!(service.total_commitments().await.unwrap(), 1);

    assert_eq!(service.get_commitment(999).await.unwrap(), None);

    assert_eq!(
        service.list_commitments(0, 0).await.unwrap(),
        Err(RegistryError::InvalidPageSize)
    );
}

#[tokio::test]
async fn publisher_security_works() {
    let env = GtestEnv::system_default();

    let code_id = env.system().submit_code(::blackbox::WASM_BINARY);

    let program = env
        .deploy::<::blackbox_client::BlackboxClientProgram>(code_id, b"blackbox-security".to_vec())
        .create()
        .await
        .unwrap();

    let owner = ActorId::from(DEFAULT_USER_ALICE);
    let publisher = ActorId::from(DEFAULT_USER_BOB);

    let mut service = program.blackbox();
    let input = evidence_input();

    // Unauthorized publisher cannot register.
    assert_eq!(
        service
            .register_commitment(input.clone())
            .with_actor_id(publisher)
            .await
            .unwrap(),
        Err(RegistryError::Unauthorized)
    );

    // Publisher cannot authorize itself.
    assert_eq!(
        service
            .authorize_publisher(publisher)
            .with_actor_id(publisher)
            .await
            .unwrap(),
        Err(RegistryError::Unauthorized)
    );

    // Owner grants publishing permission.
    assert_eq!(
        service.authorize_publisher(publisher).await.unwrap(),
        Ok(())
    );

    assert!(service.is_authorized_publisher(publisher).await.unwrap());

    assert_eq!(service.total_publishers().await.unwrap(), 2);

    // Owner registers evidence.
    let owner_record = service
        .register_commitment(input.clone())
        .await
        .unwrap()
        .unwrap();

    assert_eq!(owner_record.publisher, owner);

    // Publisher registers the same execution ID.
    let publisher_record = service
        .register_commitment(input.clone())
        .with_actor_id(publisher)
        .await
        .unwrap()
        .unwrap();

    assert_eq!(publisher_record.publisher, publisher);
    assert_eq!(publisher_record.commitment_id, 2);

    // Independent publisher namespaces.
    assert_eq!(
        service
            .get_by_execution(owner, input.execution_id)
            .await
            .unwrap(),
        Some(owner_record.clone())
    );

    assert_eq!(
        service
            .get_by_execution(publisher, input.execution_id)
            .await
            .unwrap(),
        Some(publisher_record.clone())
    );

    // Publisher cannot overwrite existing evidence.
    assert_eq!(
        service
            .register_commitment(input.clone())
            .with_actor_id(publisher)
            .await
            .unwrap(),
        Err(RegistryError::DuplicateCommitment)
    );

    // Publisher cannot revoke permissions.
    assert_eq!(
        service
            .revoke_publisher(publisher)
            .with_actor_id(publisher)
            .await
            .unwrap(),
        Err(RegistryError::Unauthorized)
    );

    // Owner cannot revoke itself.
    assert_eq!(
        service.revoke_publisher(owner).await.unwrap(),
        Err(RegistryError::CannotRevokeOwner)
    );

    // Owner revokes publisher.
    assert_eq!(service.revoke_publisher(publisher).await.unwrap(), Ok(()));

    assert!(!service.is_authorized_publisher(publisher).await.unwrap());

    let mut new_input = input.clone();
    new_input.execution_id = [9; 16];

    // Revoked publisher cannot submit new evidence.
    assert_eq!(
        service
            .register_commitment(new_input)
            .with_actor_id(publisher)
            .await
            .unwrap(),
        Err(RegistryError::Unauthorized)
    );

    // Historical evidence remains available.
    assert_eq!(
        service.get_commitment(2).await.unwrap(),
        Some(publisher_record)
    );

    assert_eq!(service.verify_commitment(2, input).await.unwrap(), Ok(true));

    assert_eq!(service.total_commitments().await.unwrap(), 2);

    assert_eq!(service.total_publishers().await.unwrap(), 1);
}
