"""Synthetic reference evaluator. No external calls, no real-world enforcement."""
def evaluate(x):
    k=x['bm']; v=x.get
    out={'automatic_guilt':False,'automatic_immunity':False,'enforcement_executed':False,'total_score':None}
    if k==1:
        out.update(absolute_effect_known=v('absolute_risk') is not None and v('denominator') is not None)
    elif k==2:
        out.update(event_count=v('reported_count'), missingness_open=v('reported_count') is None)
    elif k==3:
        out.update(comparator_review_required=v('comparator_rationale_verified') is not True)
    elif k==4:
        out.update(lot_status='REVIEWABLE' if v('bmr_verified') is True else 'UNRESOLVED')
    elif k==5:
        out.update(conflict_review_required=v('funding') is True, misconduct_established=False)
    elif k==6:
        out.update(preservation_review_required=not all(v(f) is True for f in ('applicable_rule_verified','disposal_date_verified','chain_verified')), causality_status='UNRESOLVED', evidence_gap_preserved=True)
    elif k==7:
        out.update(coordination_status='EVIDENCE_FOR_REVIEW' if v('documented_coordination') is True else 'UNRESOLVED')
    elif k==8:
        out.update(verified_amount=v('amount') if v('amount_verified') is True else None, illegal_proceeds_established=False)
    elif k==9:
        out.update(consent_scope_verified=v('scope_verified') is True, counterevidence_preserved=True, reuse_review_required=v('scope_verified') is not True and v('other_lawful_basis_verified') is not True)
    elif k==10:
        out.update(procedural_stage=v('stage','UNKNOWN'), outcome_status=v('outcome','UNKNOWN'), asymmetry_review_required=v('access_asymmetry_evidence') is True, merits_established=v('merits_established') is True and v('merits_record_verified') is True)
    elif k==11:
        # A confirmed duty violation warrants a tracked remedy pathway, not execution.
        # A procedural obstacle or mere allegation preserves investigation, not sanctions.
        verified=all(v(f) is True for f in ('violation_verified','authority_scope_verified','independent_review_completed'))
        complete=verified and all(v(f) is True for f in ('remedy_order_verified','implementation_verified','remedy_scope_met'))
        out.update(gap_status='REMEDY_VERIFIED' if complete else ('ACCOUNTABILITY_GAP_OPEN' if verified else 'VERIFICATION_OPEN'),
            route='AUTHORIZED_REMEDY_REVIEW' if verified and not complete else ('MONITOR_COMPLETED_REMEDY' if complete else 'EVIDENCE_REVIEW'),
            appeal_preserved=True, victim_standing_preserved=True)
    elif k==12:
        # Trace and refer verified evidence; no asset seizure or legal conclusion.
        eligible=all(v(f) is True for f in ('benefit_verified','unlawfulness_verified','obstruction_link_verified','competent_process_verified'))
        out.update(recoverable_amount=v('amount') if eligible and v('amount_verified') is True else None,
            route='AUTHORIZED_RECOVERY_REVIEW' if eligible else 'EVIDENCE_REVIEW', counterevidence_preserved=True)
    else:
        raise ValueError('unknown research item')
    return out
