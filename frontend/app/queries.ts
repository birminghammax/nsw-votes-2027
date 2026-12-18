export const historicalCoverage = `
 select c.election as year, count(distinct c.district)::int as districts
 from contests c join results r on r.contest_id=c.id
 join retrievals t on t.id=r.retrieval_id
 where c.house='ASSEMBLY' and r.finalised and t.tier='VERIFIED'
 and r.available_at<=now() group by c.election`;

export const publications = `
select f.id::text, f.kind, p.published_at,f.calculated_at,f.as_of,f.model_version,
 (f.synthetic or coalesce(lower(f.statewide->>'demo')='true',false)
 or coalesce(lower(f.statewide->>'synthetic')='true',false)
 or coalesce(lower(f.assumptions->>'synthetic')='true',false)
 or coalesce(lower(f.assumptions->>'demo')='true',false)) demo,
 (select coalesce(jsonb_object_agg(key,value),'{}') from jsonb_each(statewide)
 where key in ('mean','lower','upper','scorecard') and jsonb_typeof(value)='object') statewide,
 s.draws,s.seat_distribution distribution,
 case when s.draws>0 then json_build_object('Labor',labor_majorities::float/s.draws,
 'Coalition',coalition_majorities::float/s.draws,'Hung',hung::float/s.draws,'Other',other_majorities::float/s.draws) end probabilities,
 coalesce((select json_object_agg(c.district,json_build_object('win',e.win_probabilities,
 'primary',e.primary_estimates,'pairs',e.tcp_pairs,'tipping',e.tipping_probability,'exhaustion',e.exhaustion,
 'evidence',e.evidence_note,'margin',e.margin_intervals->'margin','swing',e.margin_intervals->'swing',
 'uncertainty',e.margin_intervals->'uncertainty','flip',e.margin_intervals->'flip'))
 from electorate_forecasts e join contests c on c.id=e.contest_id where e.forecast_id=f.id),'{}') seats
 from publications p join forecasts f on f.id=p.forecast_id left join simulations s using(forecast_id)
 where p.published_at<=now() and f.election='2027' and f.house='ASSEMBLY'
 order by p.published_at desc,f.id desc`;

export const polls = `
with verified as (
 select v.* from poll_revisions v where v.published_at between '2023-01-01' and now()
 and (select tier from reviews r where r.poll_id=v.poll_id and r.revision=v.revision
 order by reviewed_at desc,id desc limit 1)='VERIFIED'
)
select p.id::text,v.revision,s.name pollster,p.district,v.published_at,v.field_start,v.field_end,
 v.sample_size,v.effective_size,v.sponsor,v.population,v.mode,v.weighting,v.undecided_method,
 v.preference_method,v.overlap_group,v.questions,v.estimates,
 array(select url from poll_links l where l.poll_id=p.id and l.revision=v.revision
 union select url from retrievals where id=v.primary_retrieval and url is not null) links,
 (select weight from forecast_polls fp join reviews r on fp.review_id=r.id
 where fp.forecast_id=$1 and fp.poll_id=p.id and r.revision=v.revision) weight,
 (select json_agg(json_build_object('revision',revision,'recorded_at',recorded_at,
 'change_reason',change_reason,'estimates',estimates) order by revision desc)
 from verified where poll_id=p.id) revisions
 from polls p join sources s on s.id=p.pollster join verified v on v.poll_id=p.id
 where p.house='ASSEMBLY' and (p.district is null or p.boundary_code='NSW-2021')
 and v.revision=(select max(revision) from poll_revisions where poll_id=p.id)
 order by v.published_at desc`;

export const districts = `
select d.name,d.region,
 array(select distinct jsonb_build_object('suburb',suburb,'postcode',postcode)
 from localities l join retrievals t on l.retrieval_id=t.id where t.tier='VERIFIED'
 and l.boundary_code=d.boundary_code and l.district=d.name) places,
 array(select json_build_object('name',a.full_name,'party',a.party,'incumbent',a.incumbent)
 from contests c join candidates a on c.id=a.contest_id join retrievals t on a.source_id=t.id
 where c.district=d.name and c.election='2027' and t.tier='VERIFIED' order by ballot_position) candidates,
 array(select json_build_object('year',c.election,'formal',r.formal,'exhausted',r.exhausted,'url',t.url,
 'candidates',array(select json_build_object('name',a.full_name,'party',a.party,'elected',b.elected,
 'primary',b.primary_votes,'tcp',b.tcp_votes) from candidate_results b join candidates a on a.id=b.candidate_id
 where b.result_id=r.id order by b.tcp_votes desc nulls last),
 'transfers',array(select json_build_object('round',x.round_no,'from',a.full_name,'to',b.full_name,'votes',x.votes)
 from transfers x join candidates a on a.id=x.from_candidate left join candidates b on b.id=x.to_candidate
 where x.result_id=r.id order by x.round_no))
 from contests c join results r on r.contest_id=c.id join retrievals t on t.id=r.retrieval_id
 where c.district=d.name and c.boundary_code=d.boundary_code and r.finalised and t.tier='VERIFIED'
 and r.available_at<=now() and r.id=(select r2.id from results r2 where r2.contest_id=c.id and r2.available_at<=now()
 order by r2.available_at desc,r2.id desc limit 1) order by c.election desc) results,
 array(select distinct on (a.census_year,a.variable) json_build_object('year',a.census_year,
 'variable',a.variable,'unit',a.unit,'value',a.value,'method',a.geography_method)
 from abs_demographics a join retrievals t on t.id=a.retrieval_id where a.boundary_code=d.boundary_code
 and a.district=d.name and t.tier='VERIFIED' and a.available_at<=now()
 order by a.census_year,a.variable,a.available_at desc) census
 from electorates d where d.boundary_code='NSW-2021' order by d.name`;

export const boundaries = `
 select 'Feature' type,json_build_object('name',district) properties,geometry
 from district_geometries g join boundary_sets b on b.code=g.boundary_code and b.geometry_source=g.retrieval_id
 join retrievals t on t.id=g.retrieval_id where t.tier='VERIFIED' and b.code='NSW-2021'`;
export const matrix = `
 select districts,blocs,encode(winners,'base64') winners from public_draws
 join publications using(forecast_id) join forecasts f on f.id=forecast_id join simulations using(forecast_id)
 where published_at<=now() and election='2027' and kind='ELECTION_DAY'
 and forecast_id=$1 and octet_length(winners)=93*draws`;
