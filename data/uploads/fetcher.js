async function getData(id) {
    if (id == null) return;
    const res = await fetch('/data/' + id);
    return await res.json();
}
