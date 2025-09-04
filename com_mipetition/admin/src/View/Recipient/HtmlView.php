<?php
/**
 * @package     Joomla.Administrator
 * @subpackage  com_mipetition
 */

namespace Joomla\Component\Mipetition\Administrator\View\Recipient;

\defined('_JEXEC') or die;

use Joomla\CMS\MVC\View\HtmlView as BaseHtmlView;
use Joomla\CMS\Toolbar\ToolbarHelper;
use Joomla\CMS\Language\Text;

/**
 * View class for editing a recipient.
 */
class HtmlView extends BaseHtmlView
{
    protected $form;
    protected $item;

    public function display($tpl = null)
    {
        $this->form = $this->get('Form');
        $this->item = $this->get('Item');

        $title = ($this->item && $this->item->id)
            ? Text::_('COM_MIPETITION_RECIPIENT_EDIT_TITLE')
            : Text::_('COM_MIPETITION_RECIPIENT_NEW_TITLE');
        ToolbarHelper::title($title, 'envelope');
        ToolbarHelper::apply('recipient.apply');
        ToolbarHelper::save('recipient.save');
        ToolbarHelper::cancel('recipient.cancel');

        parent::display($tpl);
    }
}
