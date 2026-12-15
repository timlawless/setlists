-- Setlists SQL v19: let band members see each other's email addresses on the Band members screen.
-- Run this in the Supabase SQL Editor BEFORE uploading the new index.html. Safe to run more than once.
-- Independent of v18: it does not matter whether v18 has been run.
--
-- What it does: adds one function, band_member_emails(p_band). For a band that the signed-in person belongs to,
-- it returns each member's user id and email address. For anyone else (a person who is not in that band, or a
-- visitor who is not signed in) it returns nothing. Email addresses live in Supabase's own login table
-- (auth.users), which the app cannot read directly, so a function is the only way to show them.
--
-- What it does not do: it changes no table, no row-level-security policy and no existing function, and it does
-- not copy any email address into the public tables. Email addresses are shown to every member of the band
-- (a decision recorded in docs/architecture.md); they are never shown across bands.
--
-- Until this file is run the app still works: the Band members screen just shows no email addresses.

create or replace function public.band_member_emails(p_band uuid)
returns table (user_id uuid, email text)
language sql stable security definer set search_path = public as $$
  select m.user_id, u.email::text
    from public.band_members m
    join auth.users u on u.id = m.user_id
   where m.band_id = p_band
     and public.is_band_member(p_band);
$$;

revoke all on function public.band_member_emails(uuid) from public, anon;
grant execute on function public.band_member_emails(uuid) to authenticated;

-- Check (optional): replace BAND-ID with one of your band ids (Table Editor, bands). In the SQL Editor you run as
-- an administrator with no signed-in person, so this returns no rows; the real check is the Band members screen
-- in the app, which should now show an email address under each name.
--   select * from public.band_member_emails('BAND-ID');
