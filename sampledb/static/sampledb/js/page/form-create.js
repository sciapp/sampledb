'use strict';
/* eslint-env jquery */

function setupBatchNamePreview () {
  const template = $('#batch-name-preview');
  if (!template.length) {
    return;
  }
  const form = template.closest('form');
  const first = form.find('[name="input_first_number_batch"]');
  const last = form.find('[name="input_last_number_batch"]');
  const count = form.find('[name="input_num_batch_objects"]');
  const nameFields = '[name="object__name__text"], [name^="object__name__text_"]';
  const languageInput = form.find('[name="object__name__text_languages"]');
  const previews = form.find(nameFields).not(languageInput).map(function () {
    const field = $(this);
    const inputGroup = field.closest('[data-sampledb-language-input-for], .bootstrap-select');
    const preview = $(template[0].content.firstElementChild.cloneNode(true));
    preview.insertAfter(inputGroup.length ? inputGroup : field);
    const language = this.name === 'object__name__text' ? 'en' : this.name.slice('object__name__text_'.length);
    preview.find('.batch-name-preview-first, .batch-name-preview-last-value').attr('lang', language);
    return { field, language, preview };
  }).get();
  let suffixes = [];
  let previousNumbers;
  let timer;
  let request;

  function renderPreview () {
    const languages = new Set(['en'].concat(languageInput.val() || []));
    for (const { field, language, preview } of previews) {
      const baseName = field.val() || '';
      const names = languages.has(language) ? suffixes.map(suffix => baseName + suffix) : [];
      preview.find('.batch-name-preview-first').text(names[0] || '');
      preview.find('.batch-name-preview-last').prop('hidden', names.length < 2);
      preview.find('.batch-name-preview-last-value').text(names[1] || '');
      preview.prop('hidden', !names.some(Boolean));
    }
  }

  function updateNumbers () {
    const firstValue = first.val();
    const countValue = count.val();
    const numbers = JSON.stringify([firstValue, countValue]);
    if (numbers === previousNumbers) {
      return;
    }
    previousNumbers = numbers;
    clearTimeout(timer);
    if (request) {
      request.abort();
    }
    last.val('');
    suffixes = [];
    renderPreview();

    const firstNumber = first[0].valueAsNumber;
    const batchSize = count[0].valueAsNumber;
    const validFirst = Number.isInteger(firstNumber);
    const validCount = Number.isInteger(batchSize) && count[0].validity.valid;
    first.parent().toggleClass('has-error', !validFirst);
    count.parent().toggleClass('has-error', !validCount);
    if (!validFirst || !validCount) {
      return;
    }

    timer = setTimeout(function () {
      request = $.ajax({
        url: form.attr('action'),
        method: 'POST',
        dataType: 'json',
        data: {
          csrf_token: form.find('[name="csrf_token"]').val(),
          preview_batch_suffixes: '1',
          input_first_number_batch: firstValue,
          input_num_batch_objects: countValue
        }
      }).done(function (response) {
        last.val(response.last_number);
        suffixes = response.suffixes;
        renderPreview();
      }).fail(function (_, status) {
        if (status !== 'abort') {
          previousNumbers = undefined;
        }
      }).always(function () {
        request = null;
      });
    }, 200);
  }

  first.add(count).on('input change', updateNumbers);
  form.on('input change changed.bs.select', nameFields, renderPreview);
  form.on('sampledb:recipe-applied', renderPreview);
  updateNumbers();
}

$(function () {
  setupBatchNamePreview();
  $('form').on('submit', function () {
    const permissionsMethod = $('[name="permissions_method"]:checked').val();
    const permissionsHelpBlock = $('#permissionsHelpBlock');
    permissionsHelpBlock.text('');
    permissionsHelpBlock.parent().parent().find('.has-error').removeClass('has-error');
    if (permissionsMethod === 'copy_permissions') {
      const permissionsObjectIDSelect = $('[name="copy_permissions_object_id"]');
      if (permissionsObjectIDSelect.selectpicker().val() === null) {
        permissionsHelpBlock.text(window.getTemplateValue('translations.select_an_object_to_copy_permissions_from'));
        permissionsHelpBlock.parent().addClass('has-error');
        permissionsObjectIDSelect.parent().parent().addClass('has-error');
        return false;
      }
    } else if (permissionsMethod === 'permissions_for_project') {
      const permissionsProjectIDSelect = $('[name="permissions_for_project_project_id"]');
      if (permissionsProjectIDSelect.selectpicker().val() === null) {
        permissionsHelpBlock.text(window.getTemplateValue('translations.select_a_project_group_to_give_permissions_to'));
        permissionsHelpBlock.parent().addClass('has-error');
        permissionsProjectIDSelect.parent().parent().addClass('has-error');
        return false;
      }
    } else if (permissionsMethod === 'permissions_for_group') {
      const permissionsGroupIDSelect = $('[name="permissions_for_group_group_id"]');
      if (permissionsGroupIDSelect.selectpicker().val() === null) {
        permissionsHelpBlock.text(window.getTemplateValue('translations.select_a_basic_group_to_give_permissions_to'));
        permissionsHelpBlock.parent().addClass('has-error');
        permissionsGroupIDSelect.parent().parent().addClass('has-error');
        return false;
      }
    }

    return true;
  });
  if (window.getTemplateValue('user_has_basic_groups')) {
    $('select[name="permissions_for_group_group_id"]').on('show.bs.select', function () {
      $('input[name="permissionsMethod"][value="permissions_for_group"]').prop('checked', true);
    }).selectpicker('val', window.getTemplateValue('permissions_for_group_group_id'));
  }
  if (window.getTemplateValue('user_has_project_groups')) {
    $('select[name="permissions_for_project_project_id"]').on('show.bs.select', function () {
      $('input[name="permissions_method"][value="permissions_for_project"]').prop('checked', true);
    }).selectpicker('val', window.getTemplateValue('permissions_for_project_project_id'));
  }
  if (window.getTemplateValue('user_can_copy_permissions')) {
    const permissionsObjectIDSelect = $('select[name="copy_permissions_object_id"]');
    permissionsObjectIDSelect.on('show.bs.select', function () {
      $('input[name="permissions_method"][value="copy_permissions"]').prop('checked', true);
    });
    if (permissionsObjectIDSelect.data('sampledbDefaultSelected')) {
      permissionsObjectIDSelect.selectpicker('val', permissionsObjectIDSelect.data('sampledbDefaultSelected'));
    } else {
      permissionsObjectIDSelect.selectpicker('val', null);
    }
  }
  if (window.getTemplateValue('show_selecting_modal')) {
    $('#selectionModal').modal('show');
  }
  $('input[name="permissions_method"]').on('change', function () {
    const permissionsMethod = $('input[name="permissions_method"]:checked').val();
    $('input[name="use_default_shares"]').prop('disabled', permissionsMethod !== 'default_permissions').parent().toggleClass('text-muted', permissionsMethod !== 'default_permissions');
  }).trigger('change');
});
